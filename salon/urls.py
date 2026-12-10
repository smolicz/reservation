from django.urls import path

from salon import views

app_name = "salon"

urlpatterns = [
    path("", views.home, name="home"),
    path("reviews/", views.reviews, name="reviews"),
    path("book/", views.book, name="book"),
    path("book/check-email/", views.booked_check_email, name="booked_check_email"),
    path("b/<str:token>/", views.booking_detail, name="booking"),
    path("b/<str:token>/confirm/", views.confirm, name="confirm"),
    path("b/<str:token>/move/", views.booking_move, name="booking_move"),
    path("b/<str:token>/calendar.ics", views.booking_ics, name="booking_ics"),
    path("b/<str:token>/review/", views.review, name="review"),
    path("me/", views.me, name="me"),
    path("me/login/", views.login, name="login"),
    path("me/login/with/<str:provider>/", views.social_start, name="social_start"),
    path("me/login/with/<str:provider>/back/", views.social_back, name="social_back"),
    path("me/login/social/done/", views.social_done, name="social_done"),
    path("me/login/<str:token>/", views.login_link, name="login_link"),
    path("me/logout/", views.logout, name="logout"),
    path("packages/", views.package_list, name="packages"),
    path("packages/<int:pk>/", views.package_buy, name="package_buy"),
    path("packages/p/<str:token>/", views.package_pass, name="package_pass"),
    path("waitlist/", views.waitlist_join, name="waitlist_join"),
    path("waitlist/sent/", views.waitlist_sent, name="waitlist_sent"),
    path("waitlist/<str:token>/", views.waitlist_entry, name="waitlist_entry"),
    path("imprint/", views.legal, {"page": "imprint"}, name="imprint"),
    path("privacy/", views.legal, {"page": "privacy"}, name="privacy"),
    path("terms/", views.legal, {"page": "terms"}, name="terms"),
    path("review-rules/", views.legal, {"page": "reviews"}, name="review_rules"),
    path("vouchers/", views.voucher_buy, name="vouchers"),
    path("vouchers/check/", views.voucher_check, name="voucher_check"),
    path("vouchers/<str:token>/", views.voucher_detail, name="voucher"),
]
