from django.urls import path

from signups import views

urlpatterns = [
    path("", views.home, name="home"),
    path("calendar.ics", views.club_calendar, name="club_calendar"),
    path("s/<str:public_id>/", views.session_detail, name="session_detail"),
    path("s/<str:public_id>/calendar.ics", views.session_calendar, name="session_calendar"),
    path("s/<str:public_id>/picture/<str:size>.jpg", views.session_picture, name="session_picture"),
    path("s/<str:public_id>/card-<str:version>.jpg", views.session_card, name="session_card"),
    path("s/<str:public_id>/sent/", views.signup_sent, name="signup_sent"),
    path("privacy/", views.privacy, name="privacy"),
    path("my/", views.my_signups, name="my_signups"),
    path("my/sent/", views.my_sent, name="my_sent"),
    path("c/<str:token>/", views.confirm, name="confirm"),
    path("m/<str:token>/", views.manage, name="manage"),
]
