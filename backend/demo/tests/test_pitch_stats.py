from django.core.management import call_command

from demo.stats import pitch_stats
from sessions_app.models import RideRequest, SessionFeedback


def test_pitch_stats_count_real_riders_only(make_rider, make_checkin, make_goal):
    call_command("seed_demo")
    a, b = make_rider("Alice"), make_rider("Bob")
    make_rider("Staff", is_staff=True)
    judge = make_rider("Judge A")
    judge.email = "judge-a@example.com"
    judge.save()
    a_in, b_in = make_checkin(a), make_checkin(b)
    request = RideRequest.objects.create(
        sender=a, receiver=b, sender_checkin=a_in, receiver_checkin=b_in, status="accepted"
    )
    SessionFeedback.objects.create(ride_request=request, rider=a, happened=True)
    SessionFeedback.objects.create(ride_request=request, rider=b, happened=True)
    make_goal(a, "Ollie", landed=True)

    stats = pitch_stats()
    assert stats["riders_signed_up"] == 2
    assert stats["profiles_complete"] == 2
    assert stats["check_ins"] == 2
    assert stats["riders_who_checked_in"] == 2
    assert stats["ride_requests_accepted"] == 1
    assert stats["sessions_that_happened"] == 1
    assert stats["tricks_landed"] == 1
    # The demo challenge's landings are by demo riders, so they don't count.
    assert stats["trick_of_the_month_confirmed"] == 0
    assert stats["top_venues"] == [("SnowWorld Zoetermeer", 2)]
