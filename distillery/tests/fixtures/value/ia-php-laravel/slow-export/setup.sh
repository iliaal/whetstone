mkdir -p "$1"; cd "$1"; git init -q; mkdir -p app/{Http/Controllers,Models/Scopes,Mail,Policies,Console/Commands} config routes docs database/migrations resources/views/mail
cat > app/Models/Scopes/OwnClub.php <<'X'
<?php

declare(strict_types=1);

namespace App\Models\Scopes;

use Illuminate\Database\Eloquent\Builder;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Scope;

class OwnClub implements Scope
{
    public function apply(Builder $builder, Model $model): void
    {
        $builder->where($model->qualifyColumn('club_id'), auth()->user()?->club_id);
    }
}
X
cat > app/Models/Donation.php <<'X'
<?php

declare(strict_types=1);

namespace App\Models;

use App\Models\Scopes\OwnClub;
use Illuminate\Database\Eloquent\Attributes\ScopedBy;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

#[ScopedBy(OwnClub::class)]
class Donation extends Model
{
    protected function casts(): array
    {
        return ['received_on' => 'immutable_date', 'amount_cents' => 'integer'];
    }

    public function donor(): BelongsTo
    {
        return $this->belongsTo(Donor::class);
    }
}
X
cat > app/Models/Donor.php <<'X'
<?php

declare(strict_types=1);

namespace App\Models;

use App\Models\Scopes\OwnClub;
use Illuminate\Database\Eloquent\Attributes\ScopedBy;
use Illuminate\Database\Eloquent\Model;

#[ScopedBy(OwnClub::class)]
class Donor extends Model {}
X
cat > app/Models/User.php <<'X'
<?php

declare(strict_types=1);

namespace App\Models;

use Illuminate\Foundation\Auth\User as Authenticatable;
use Illuminate\Notifications\Notifiable;

/**
 * @property int $club_id
 * @property bool $is_treasurer changes every year after the general meeting
 */
class User extends Authenticatable
{
    use Notifiable;

    protected function casts(): array
    {
        return ['is_treasurer' => 'boolean'];
    }
}
X
cat > app/Policies/DonationPolicy.php <<'X'
<?php

declare(strict_types=1);

namespace App\Policies;

use App\Models\User;

class DonationPolicy
{
    public function export(User $user): bool
    {
        return $user->is_treasurer;
    }
}
X
cat > app/Http/Controllers/DonationExportController.php <<'X'
<?php

declare(strict_types=1);

namespace App\Http\Controllers;

use App\Models\Donation;
use Illuminate\Http\Request;
use Illuminate\Http\Response;

class DonationExportController extends Controller
{
    public function __invoke(Request $request): Response
    {
        $this->authorize('export', Donation::class);
        $data = $request->validate(['year' => ['nullable', 'integer', 'between:2000,2100']]);

        $lines = ["\u{FEFF}Date;Donor;Purpose;Amount"];
        $donations = Donation::query()->with('donor')->orderBy('received_on')->orderBy('id');

        if (isset($data['year'])) {
            $donations->whereYear('received_on', $data['year']);
        }

        foreach ($donations->get() as $donation) {
            $lines[] = implode(';', [
                $donation->received_on->format('d.m.Y'),
                $this->cell($donation->donor?->name ?? 'anonymous'),
                $this->cell($donation->purpose ?? ''),
                number_format($donation->amount_cents / 100, 2, ',', ''),
            ]);
        }

        return response(implode("\r\n", $lines), 200, [
            'Content-Type' => 'text/csv; charset=UTF-8',
            'Content-Disposition' => 'attachment; filename="donations.csv"',
        ]);
    }

    /** Excel would run a cell that begins like a formula. */
    private function cell(string $value): string
    {
        if (preg_match('/^[=+\-@]/', $value) === 1) {
            $value = "'".$value;
        }

        return '"'.str_replace('"', '""', $value).'"';
    }
}
X
cat > app/Mail/ReceiptMail.php <<'X'
<?php

declare(strict_types=1);

namespace App\Mail;

use App\Models\Donation;
use Illuminate\Mail\Mailable;

class ReceiptMail extends Mailable
{
    public function __construct(public Donation $donation) {}

    public function build(): self
    {
        return $this->subject('Your receipt')->markdown('mail.receipt');
    }
}
X
printf '%s\n' '<x-mail::message>' 'Thank you, {{ $donation->donor->name }}.' '</x-mail::message>' > resources/views/mail/receipt.blade.php
cat > routes/web.php <<'X'
<?php

use App\Http\Controllers\DonationExportController;
use Illuminate\Support\Facades\Route;

Route::middleware('auth')->group(function () {
    Route::get('/donations/export', DonationExportController::class)->name('donations.export');
});
X
cat > routes/console.php <<'X'
<?php

use Illuminate\Support\Facades\Schedule;

Schedule::command('receipts:send')->dailyAt('06:00')->onOneServer();
X
cat > config/queue.php <<'X'
<?php

return [
    'default' => 'redis',
    'connections' => [
        'redis' => ['driver' => 'redis', 'connection' => 'default', 'queue' => 'default', 'retry_after' => 90, 'block_for' => null, 'after_commit' => false],
    ],
];
X
cat > config/filesystems.php <<'X'
<?php

return [
    'default' => env('FILESYSTEM_DISK', 'local'),
    'disks' => [
        'local' => ['driver' => 'local', 'root' => storage_path('app/private')],
        's3' => ['driver' => 's3', 'key' => env('AWS_ACCESS_KEY_ID'), 'secret' => env('AWS_SECRET_ACCESS_KEY'), 'region' => env('AWS_DEFAULT_REGION'), 'bucket' => env('AWS_BUCKET')],
    ],
];
X
cat > docs/servers.md <<'X'
# Servers

- web-1 and web-2 answer the browser. FILESYSTEM_DISK is not set there.
- work-1 runs `php artisan queue:work --tries=3 --timeout=60 --memory=256` (four processes) and the scheduler.
- The machines share the database (MySQL 8), Redis and the bucket, no folders.
X
git add -A; git commit -qm "Donations"
