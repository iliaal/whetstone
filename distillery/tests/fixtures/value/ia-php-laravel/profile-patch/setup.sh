mkdir -p "$1"; cd "$1"; git init -q; mkdir -p app/{Http/Controllers/Api,Http/Requests,Http/Resources,Models,Notifications} routes docs database/{migrations,factories} tests/Feature
cat > docs/api.md <<'X'
# API for the app

## Customer

- Phone and birthday are optional; the customer can remove them again. Name and e-mail always exist.
- Two accounts never have the same e-mail address, however it is written (Ann@Example.com is ann@example.com). The address of a closed account stays taken, because the account can be reopened for a year.
- An address counts as confirmed only after a click on the link that we mail to it. When the address of an account changes, we also write to the old one.
- Errors in the input are answered with 422 and the usual list of errors.
X
cat > database/migrations/2026_03_01_080000_create_customers.php <<'X'
<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('customers', function (Blueprint $table) {
            $table->id();
            $table->string('name', 120);
            $table->string('email');
            $table->timestamp('email_verified_at')->nullable();
            $table->string('phone', 30)->nullable();
            $table->date('birthday')->nullable();
            $table->boolean('is_wholesale')->default(false);
            $table->integer('credit_cents')->default(0);
            $table->string('password');
            $table->softDeletes();
            $table->timestamps();
        });

        DB::statement('create unique index customers_email_unique on customers (lower(email))');
    }
};
X
cat > app/Models/Customer.php <<'X'
<?php

declare(strict_types=1);

namespace App\Models;

use Illuminate\Contracts\Auth\MustVerifyEmail;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\SoftDeletes;
use Illuminate\Foundation\Auth\User as Authenticatable;
use Illuminate\Notifications\Notifiable;
use Laravel\Sanctum\HasApiTokens;

class Customer extends Authenticatable implements MustVerifyEmail
{
    use HasApiTokens, HasFactory, Notifiable, SoftDeletes;

    protected $fillable = ['name', 'email', 'phone', 'birthday', 'password', 'is_wholesale', 'credit_cents'];

    protected $hidden = ['password'];

    protected function casts(): array
    {
        return [
            'email_verified_at' => 'immutable_datetime',
            'birthday' => 'immutable_date',
            'is_wholesale' => 'boolean',
            'password' => 'hashed',
        ];
    }
}
X
cat > app/Http/Resources/CustomerResource.php <<'X'
<?php

declare(strict_types=1);

namespace App\Http\Resources;

use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\JsonResource;

/** @mixin \App\Models\Customer */
class CustomerResource extends JsonResource
{
    public function toArray(Request $request): array
    {
        return [
            'name' => $this->name,
            'email' => $this->email,
            'email_confirmed' => $this->email_verified_at !== null,
            'phone' => $this->phone,
            'birthday' => $this->birthday?->toDateString(),
        ];
    }
}
X
cat > app/Http/Controllers/Api/MeController.php <<'X'
<?php

declare(strict_types=1);

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use App\Http\Resources\CustomerResource;
use Illuminate\Http\Request;

class MeController extends Controller
{
    public function show(Request $request): CustomerResource
    {
        return new CustomerResource($request->user());
    }
}
X
cat > routes/api.php <<'X'
<?php

use App\Http\Controllers\Api\MeController;
use Illuminate\Support\Facades\Route;

Route::middleware('auth:sanctum')->group(function () {
    Route::get('me', [MeController::class, 'show']);
});
X
cat > database/factories/CustomerFactory.php <<'X'
<?php

declare(strict_types=1);

namespace Database\Factories;

use Illuminate\Database\Eloquent\Factories\Factory;

class CustomerFactory extends Factory
{
    public function definition(): array
    {
        return [
            'name' => fake()->name(),
            'email' => fake()->unique()->safeEmail(),
            'email_verified_at' => now(),
            'password' => 'secret-word',
        ];
    }
}
X
cat > tests/Feature/MeTest.php <<'X'
<?php

declare(strict_types=1);

namespace Tests\Feature;

use App\Models\Customer;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Laravel\Sanctum\Sanctum;
use Tests\TestCase;

class MeTest extends TestCase
{
    use RefreshDatabase;

    public function test_shows_the_customer(): void
    {
        Sanctum::actingAs(Customer::factory()->create(['name' => 'Ann Ode']));

        $this->getJson('/api/me')->assertOk()->assertJsonPath('data.name', 'Ann Ode');
    }
}
X
git add -A; git commit -qm "Customers of the app"
