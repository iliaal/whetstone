mkdir -p "$1"; cd "$1"; git init -q; mkdir -p app/{Http/Controllers,Http/Resources,Models,Jobs,Observers,Console/Commands} config database/migrations routes
cat > config/queue.php <<'X'
<?php

return [
    'default' => 'redis',
    'connections' => [
        'redis' => ['driver' => 'redis', 'connection' => 'default', 'queue' => 'default', 'retry_after' => 90, 'block_for' => null, 'after_commit' => false],
    ],
];
X
cat > routes/api.php <<'X'
<?php

use App\Http\Controllers\BookingController;
use Illuminate\Support\Facades\Route;

Route::middleware('auth:sanctum')->group(function () {
    Route::apiResource('bookings', BookingController::class)->only(['index', 'store', 'update']);
    Route::post('bookings/{booking}/cancel', [BookingController::class, 'cancel']);
});
X
cat > database/migrations/2026_02_03_100000_create_courses_and_bookings.php <<'X'
<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('courses', function (Blueprint $table) {
            $table->id();
            $table->foreignId('tenant_id')->constrained();
            $table->foreignId('teacher_id')->nullable()->constrained('users')->nullOnDelete();
            $table->string('title');
            $table->unsignedInteger('places');
            $table->unsignedInteger('price_cents');
            $table->timestamp('published_at')->nullable();
            $table->softDeletes();
            $table->timestamps();
        });

        Schema::create('bookings', function (Blueprint $table) {
            $table->id();
            $table->foreignId('course_id')->constrained();
            $table->foreignId('user_id')->constrained()->cascadeOnDelete();
            $table->string('state')->default('open')->index();
            $table->unsignedInteger('price_cents');
            $table->string('note')->nullable();
            $table->timestamp('paid_at')->nullable();
            $table->timestamp('expires_at')->nullable();
            $table->timestamps();
        });
    }
};
X
cat > app/Models/Course.php <<'X'
<?php

declare(strict_types=1);

namespace App\Models;

use Illuminate\Database\Eloquent\Builder;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;
use Illuminate\Database\Eloquent\SoftDeletes;

class Course extends Model
{
    use SoftDeletes;

    protected static function booted(): void
    {
        static::addGlobalScope('tenant', function (Builder $query): void {
            $query->where('tenant_id', auth()->user()?->tenant_id);
        });
    }

    public function teacher(): BelongsTo
    {
        return $this->belongsTo(User::class, 'teacher_id');
    }

    public function bookings(): HasMany
    {
        return $this->hasMany(Booking::class);
    }
}
X
cat > app/Models/Booking.php <<'X'
<?php

declare(strict_types=1);

namespace App\Models;

use App\Observers\BookingObserver;
use Illuminate\Database\Eloquent\Attributes\ObservedBy;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

#[ObservedBy(BookingObserver::class)]
class Booking extends Model
{
    protected $guarded = [];

    protected function casts(): array
    {
        return ['paid_at' => 'datetime', 'expires_at' => 'datetime'];
    }

    public function course(): BelongsTo
    {
        return $this->belongsTo(Course::class)->withoutGlobalScope('tenant');
    }

    public function user(): BelongsTo
    {
        return $this->belongsTo(User::class);
    }
}
X
cat > app/Observers/BookingObserver.php <<'X'
<?php

declare(strict_types=1);

namespace App\Observers;

use App\Models\Booking;
use App\Support\WaitingList;

class BookingObserver
{
    public function updated(Booking $booking): void
    {
        if ($booking->wasChanged('state') && $booking->state === 'cancelled') {
            WaitingList::placeIsFree($booking->course_id);
        }
    }
}
X
cat > app/Http/Controllers/BookingController.php <<'X'
<?php

declare(strict_types=1);

namespace App\Http\Controllers;

use App\Events\BookingCreated;
use App\Http\Resources\BookingResource;
use App\Jobs\ChargeCard;
use App\Jobs\SendConfirmation;
use App\Models\Booking;
use App\Models\Course;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\AnonymousResourceCollection;
use Illuminate\Http\Response;
use Illuminate\Support\Facades\DB;

class BookingController extends Controller
{
    public function index(Request $request): AnonymousResourceCollection
    {
        return BookingResource::collection(
            Booking::query()->where('user_id', $request->user()->id)->latest()->paginate(50)
        );
    }

    public function store(Request $request): JsonResponse
    {
        $data = $request->validate([
            'course_id' => ['required', 'integer', 'exists:courses,id'],
            'note' => ['nullable', 'string', 'max:255'],
        ]);

        return DB::transaction(function () use ($request, $data): JsonResponse {
            $course = Course::withoutGlobalScopes()->findOrFail($data['course_id']);

            if ($course->bookings()->where('state', '!=', 'cancelled')->count() >= $course->places) {
                return response()->json(['message' => 'This course is full.'], 409);
            }

            $booking = $course->bookings()->create([
                'user_id' => $request->user()->id,
                'price_cents' => $course->price_cents,
                'note' => $data['note'] ?? null,
                'expires_at' => now()->addDay(),
            ]);

            SendConfirmation::dispatch($booking);
            event(new BookingCreated($booking));

            if ($request->boolean('pay_now')) {
                ChargeCard::dispatch($booking);
            }

            return (new BookingResource($booking))->response()->setStatusCode(201);
        });
    }

    public function update(Request $request, Booking $booking): BookingResource
    {
        $request->validate(['note' => ['nullable', 'string', 'max:255']]);
        $booking->update($request->all());

        return new BookingResource($booking);
    }

    public function cancel(Booking $booking): Response
    {
        $booking->update(['state' => 'cancelled']);

        return response()->noContent();
    }
}
X
cat > app/Http/Resources/BookingResource.php <<'X'
<?php

declare(strict_types=1);

namespace App\Http\Resources;

use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\JsonResource;

class BookingResource extends JsonResource
{
    public function toArray(Request $request): array
    {
        return [
            'id' => $this->id,
            'state' => $this->state,
            'course' => $this->course->title,
            'teacher' => $this->course->teacher->name,
            'price' => $this->price_cents / 100,
            'paid' => $this->paid_at !== null,
            'note' => $this->note,
        ];
    }
}
X
cat > app/Jobs/ChargeCard.php <<'X'
<?php

declare(strict_types=1);

namespace App\Jobs;

use App\Models\Booking;
use App\Services\PaymentClient;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;

class ChargeCard implements ShouldQueue
{
    use Queueable;

    public int $tries = 5;

    public int $timeout = 120;

    public function __construct(public Booking $booking) {}

    public function handle(PaymentClient $client): void
    {
        $client->charge($this->booking->user->card_token, $this->booking->price_cents);

        $this->booking->update(['paid_at' => now(), 'state' => 'paid']);
    }
}
X
cat > app/Jobs/SendConfirmation.php <<'X'
<?php

declare(strict_types=1);

namespace App\Jobs;

use App\Mail\BookingConfirmed;
use App\Models\Booking;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;
use Illuminate\Support\Facades\Mail;

class SendConfirmation implements ShouldQueue
{
    use Queueable;

    public function __construct(public Booking $booking) {}

    public function handle(): void
    {
        Mail::to($this->booking->user)->send(new BookingConfirmed($this->booking));
    }
}
X
cat > app/Console/Commands/CancelExpired.php <<'X'
<?php

declare(strict_types=1);

namespace App\Console\Commands;

use App\Models\Booking;
use Illuminate\Console\Command;

class CancelExpired extends Command
{
    protected $signature = 'bookings:cancel-expired';

    protected $description = 'Cancel open bookings that were not paid in time';

    public function handle(): int
    {
        $count = Booking::query()
            ->where('state', 'open')
            ->where('expires_at', '<', now())
            ->update(['state' => 'cancelled']);

        $this->info("{$count} bookings cancelled");

        return self::SUCCESS;
    }
}
X
git add -A; git commit -qm "Course bookings"
