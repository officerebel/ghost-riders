from django.core.management import call_command

from accounts.models import User
from sessions_app.models import CheckIn


def test_seed_and_clear_demo(login, make_rider, make_checkin):
    real = make_rider("Real rider")
    call_command("seed_demo")
    demo = User.objects.filter(is_demo=True)
    assert demo.count() == 15
    assert all(not u.has_usable_password() for u in demo)
    assert CheckIn.objects.filter(rider__in=demo).count() >= 15

    # Running it again replaces the demo riders instead of adding more.
    call_command("seed_demo")
    assert User.objects.filter(is_demo=True).count() == 15

    # Demo riders show up as matches with the demo flag.
    mine = make_checkin(real, minutes=600)
    matches = login(real).get(f"/api/checkins/{mine.pk}/matches/").data
    assert all(m["is_demo"] for m in matches)

    call_command("clear_demo")
    assert not User.objects.filter(is_demo=True).exists()
    assert User.objects.filter(pk=real.pk).exists()
