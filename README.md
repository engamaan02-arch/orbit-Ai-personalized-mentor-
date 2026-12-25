# Orbit · NEET 2027
Private local Django pilot. Only unverified demonstration assessments are enabled. No runtime AI, public registration or official exam configuration.

## Existing database
This version requires study 0004. Follow [backup and migration steps](docs/DEPLOYMENT.md) before running new code against an existing database. Never reseed a personal workspace.

## First setup (new empty database only)
Tested with Python 3.14 on macOS. From the repository root run

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py create_student
python manage.py runserver 127.0.0.1:8000
```

Open http://127.0.0.1:8000/ as **student** with the password chosen at setup. The seed is repeatable. On subsequent launches only activate and run the server. Reset a forgotten password with `python manage.py changepassword student`. For content administration create a separate account with `python manage.py createsuperuser` and visit /admin/.

No shared passwords. The generated local signing key and database are ignored by Git. Shell environment variables override defaults, see .env.example. No automatic dotenv loading.

## Try it
Set free minutes and save. Choose Physics, answer incorrectly, select confidence and submit. Add a cause in Review. Complete the suggested exercise and try a fresh retest independently. A correct unguessed answer schedules a check in three calendar days by default. See docs/TESTING.md and docs/PROGRESS.md.

In Review, edit a linked miss to confirm a different cause or select separate tracking. Optional guided practice never closes a mistake. Use [verification instructions](docs/TESTING.md) for the disposable browser and migration suites.
