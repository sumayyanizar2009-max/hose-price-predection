from django.db import models
from django.contrib.auth.models import User


class HousePrediction(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )

    # Dataset numeric features
    area = models.FloatField()
    bedrooms = models.IntegerField()
    bathrooms = models.IntegerField()
    stories = models.IntegerField(default=1)
    parking = models.IntegerField(default=0)
    age = models.IntegerField(default=0)
    locality_rating = models.IntegerField(default=5)

    # Dataset categorical features
    state = models.CharField(max_length=100, default="")
    district = models.CharField(max_length=100, default="")
    furnishing = models.CharField(max_length=50, default="")
    main_road = models.CharField(max_length=3, default="No")
    guest_room = models.CharField(max_length=3, default="No")
    basement = models.CharField(max_length=3, default="No")
    water_supply = models.CharField(max_length=50, default="")
    air_conditioning = models.CharField(max_length=3, default="No")
    preferred_tenant = models.CharField(max_length=50, default="")

    # Existing fields - retained for compatibility
    kitchen = models.IntegerField(default=1)
    floors = models.IntegerField(default=1)

    location = models.CharField(max_length=100, blank=True)
    house_type = models.CharField(max_length=100, blank=True)

    house_plan = models.FileField(
        upload_to="house_plans/",
        blank=True,
        null=True
    )

    predicted_price = models.FloatField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - ₹{self.predicted_price}"


class Feedback(models.Model):
    name = models.CharField(max_length=100)
    rating = models.IntegerField()
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class PasswordResetOTP(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )
    otp_hash = models.CharField(max_length=128)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    attempts = models.IntegerField(default=0)
    is_verified = models.BooleanField(default=False)