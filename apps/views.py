import pandas as pd
import pickle
# import secrets

# from datetime import timedelta
# from django.utils import timezone
# from django.core.mail import send_mail
# from django.contrib.auth.hashers import make_password, check_password
from pathlib import Path

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import login, logout, authenticate
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash

from .models import HousePrediction, Feedback, PasswordResetOTP


MODEL_PATH = Path(__file__).resolve().parent.parent / "house_price_model.pkl"


def landing_view(request):
    return render(request, "apps/landing.html")


@login_required
def home_view(request):
    user_predictions = HousePrediction.objects.filter(user=request.user)

    total_predictions = user_predictions.count()

    latest_prediction = user_predictions.order_by("-created_at").first()

    recent_predictions = user_predictions.order_by("-created_at")[:3]

    context = {
        "total_predictions": total_predictions,
        "latest_prediction": latest_prediction,
        "recent_predictions": recent_predictions,
    }

    return render(request, "apps/home.html", context)


def register_view(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")

        if not all([username, email, password, confirm_password]):
            messages.error(request, "Please fill in all fields.")

        elif password != confirm_password:
            messages.error(request, "Passwords do not match.")

        elif User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")

        elif User.objects.filter(email=email).exists():
            messages.error(request, "Email already registered.")

        else:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password
            )
            login(request, user)
            messages.success(request, "Registration successful!")
            return redirect("home")

    return render(request, "apps/register.html")


def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect("home")

        messages.error(request, "Invalid username or password.")

    return render(request, "apps/login.html")


@login_required
def predict_view(request):
    predicted_price = None

    if request.method == "POST":
        try:
            # Numeric features
            area = float(request.POST.get("area", ""))
            bedrooms = int(request.POST.get("bedrooms", ""))
            bathrooms = int(request.POST.get("bathrooms", ""))
            stories = int(request.POST.get("stories", ""))
            parking = int(request.POST.get("parking", ""))
            age = int(request.POST.get("age", ""))
            locality_rating = int(request.POST.get("locality_rating", ""))

            # Categorical features
            state = request.POST.get("state", "").strip()
            district = request.POST.get("district", "").strip()
            furnishing = request.POST.get("furnishing", "")
            main_road = request.POST.get("main_road", "")
            guest_room = request.POST.get("guest_room", "")
            basement = request.POST.get("basement", "")
            water_supply = request.POST.get("water_supply", "")
            air_conditioning = request.POST.get("air_conditioning", "")
            preferred_tenant = request.POST.get("preferred_tenant", "")

            # Existing extra fields
            location = request.POST.get("location", "").strip()
            house_plan = request.FILES.get("house_plan")

            # Validate numeric values
            if not 401 <= area <= 5996:
                raise ValueError("Area must be between 401 and 5996 sq.ft.")

            if not 1 <= bedrooms <= 5:
                raise ValueError("Bedrooms must be between 1 and 5.")

            if not 1 <= bathrooms <= 3:
                raise ValueError("Bathrooms must be between 1 and 3.")

            if not 1 <= stories <= 3:
                raise ValueError("Stories must be between 1 and 3.")

            if not 0 <= parking <= 2:
                raise ValueError("Parking must be between 0 and 2.")

            if not 0 <= age <= 49:
                raise ValueError("Age must be between 0 and 49.")

            if not 1 <= locality_rating <= 10:
                raise ValueError("Locality rating must be between 1 and 10.")

            # Validate categorical values
            valid_values = {
                
                "furnishing": [
                    "Furnished", "Semi-Furnished", "Unfurnished"
                ],
                "main_road": ["Yes", "No"],
                "guest_room": ["Yes", "No"],
                "basement": ["Yes", "No"],
                "water_supply": [
                    "Borewell", "Both", "Corporation"
                ],
                "air_conditioning": ["Yes", "No"],
                "preferred_tenant": [
                    "Bachelor", "Company", "Family"
                ]
            }

            if not state:
             raise ValueError("Please select a state.")

            if not district:
             raise ValueError("Please select a district.")

            submitted_values = {
                "furnishing": furnishing,
                "main_road": main_road,
                "guest_room": guest_room,
                "basement": basement,
                "water_supply": water_supply,
                "air_conditioning": air_conditioning,
                "preferred_tenant": preferred_tenant
}

            for field, value in submitted_values.items():
                if value not in valid_values[field]:
                    raise ValueError(f"Please select a valid {field.replace('_', ' ')}.")

            # Load trained model
            with open(MODEL_PATH, "rb") as model_file:
                model = pickle.load(model_file)

            # Prepare all 15 features
            input_data = pd.DataFrame([{
                "Area": area,
                "Bedrooms": bedrooms,
                "Bathrooms": bathrooms,
                "Stories": stories,
                "Parking": parking,
                "Age": age,
                "Locality Rating": locality_rating,
                "City": "Unknown",
                "State": state,
                "District": district,
                "Furnishing": furnishing,
                "Main Road": main_road,
                "Guest Room": guest_room,
                "Basement": basement,
                "Water Supply": water_supply,
                "Air Conditioning": air_conditioning,
                "Preferred Tenant": preferred_tenant
            }])

            # Predict price
            prediction = model.predict(input_data)[0]
            predicted_price = round(float(prediction), 2)

            # Save prediction in database
            HousePrediction.objects.create(
                user=request.user,
                area=area,
                bedrooms=bedrooms,
                bathrooms=bathrooms,
                stories=stories,
                parking=parking,
                age=age,
                locality_rating=locality_rating,
                state=state,
                district=district,
                furnishing=furnishing,
                main_road=main_road,
                guest_room=guest_room,
                basement=basement,
                water_supply=water_supply,
                air_conditioning=air_conditioning,
                preferred_tenant=preferred_tenant,
                location=location,
                house_plan=house_plan,
                predicted_price=predicted_price
            )

            messages.success(
                request,
                "Prediction completed successfully!"
            )

        except (ValueError, TypeError) as error:
            messages.error(request, f"Invalid details: {error}")

        except (OSError, pickle.UnpicklingError) as error:
            messages.error(request, f"Model loading error: {error}")

        except Exception as error:
            messages.error(request, f"Prediction error: {error}")

    return render(
        request,
        "apps/predict.html",
        {"predicted_price": predicted_price}
    )

@login_required
def history_view(request):
    predictions = HousePrediction.objects.filter(
        user=request.user
    ).order_by("-created_at")

    return render(
        request,
        "apps/history.html",
        {"predictions": predictions}
    )


@login_required
def delete_history_view(request, pk):
    if request.method == "POST":
        prediction = get_object_or_404(
            HousePrediction,
            pk=pk,
            user=request.user
        )

        if prediction.house_plan:
            prediction.house_plan.delete(save=False)

        prediction.delete()
        messages.success(request, "Prediction deleted successfully.")

    return redirect("history")


@login_required
def clear_history_view(request):
    if request.method == "POST":
        predictions = HousePrediction.objects.filter(user=request.user)

        for prediction in predictions:
            if prediction.house_plan:
                prediction.house_plan.delete(save=False)

        predictions.delete()
        messages.success(request, "History cleared successfully.")

    return redirect("history")


def logout_view(request):
    logout(request)
    return redirect("home")

def learn_more_view(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        rating = request.POST.get("rating", "")
        message = request.POST.get("message", "").strip()

        if name and rating and message:
            Feedback.objects.create(
                name=name,
                rating=int(rating),
                message=message
            )
            messages.success(request, "Thank you! Your feedback was submitted.")
            return redirect("learn_more")

        messages.error(request, "Please fill in all fields.")

    return render(request, "apps/learn_more.html")

@login_required
def profile_view(request):
    return render(request, "apps/profile.html")


@login_required
def settings_view(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()

        if not username or not email:
            messages.error(request, "Please fill in all fields.")

        elif User.objects.filter(username=username).exclude(
            pk=request.user.pk
        ).exists():
            messages.error(request, "Username already exists.")

        elif User.objects.filter(email=email).exclude(
            pk=request.user.pk
        ).exists():
            messages.error(request, "Email already registered.")

        else:
            request.user.username = username
            request.user.email = email
            request.user.save()

            messages.success(request, "Profile updated successfully!")
            return redirect("settings")

    return render(request, "apps/settings.html")

@login_required
def password_change_view(request):
    form = PasswordChangeForm(user=request.user)

    if request.method == "POST":
        form = PasswordChangeForm(
            user=request.user,
            data=request.POST
        )

        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Password changed successfully!")
            return redirect("profile")

    return render(
        request,
        "apps/password_change.html",
        {"form": form}
    )


#     import secrets

# from datetime import timedelta
# from django.utils import timezone
# from django.core.mail import send_mail
# from django.contrib.auth.hashers import make_password, check_password

# def password_reset_request_view(request):
#     if request.method == "POST":
#         email = request.POST.get("email", "").strip()

#         user = User.objects.filter(email__iexact=email).first()

#         if user:
#             recent_otp = PasswordResetOTP.objects.filter(
#                 user=user,
#                 created_at__gte=timezone.now() - timedelta(seconds=60)
#             ).exists()

#             if not recent_otp:
#                 otp = f"{secrets.randbelow(1000000):06d}"

#                 PasswordResetOTP.objects.filter(user=user).delete()

#                 PasswordResetOTP.objects.create(
#                     user=user,
#                     otp_hash=make_password(otp),
#                     expires_at=timezone.now() + timedelta(minutes=5)
#                 )

#                 send_mail(
#                     subject="HouseValue Password Reset OTP",
#                     message=f"Your password reset OTP is {otp}. It expires in 5 minutes.",
#                     from_email=None,
#                     recipient_list=[user.email],
#                     fail_silently=False,
#                 )
#         request.session["password_reset_email"] = email.lower()
#         messages.success(
#             request,
#             "If this email is registered, an OTP will be sent."
#         )
#         return redirect("password_reset_verify")

#     return render(request, "apps/password_reset_request.html")

#     def password_reset_verify_view(request):
#     email = request.session.get("password_reset_email")

#     if not email:
#         return redirect("password_reset_request")

#     user = User.objects.filter(email__iexact=email).first()

#     if request.method == "POST":
#         otp = request.POST.get("otp", "").strip()

#         if not user:
#             messages.error(request, "Invalid or expired OTP.")
#         else:
#             otp_record = PasswordResetOTP.objects.filter(
#                 user=user,
#                 is_verified=False
#             ).order_by("-created_at").first()

#             if not otp_record or otp_record.expires_at <= timezone.now():
#                 messages.error(request, "OTP expired. Please request a new one.")

#             elif otp_record.attempts >= 5:
#                 messages.error(request, "Too many attempts. Request a new OTP.")

#             else:
#                 otp_record.attempts += 1
#                 otp_record.save()

#                 if check_password(otp, otp_record.otp_hash):
#                     otp_record.is_verified = True
#                     otp_record.save()

#                     request.session["password_reset_verified"] = True
#                     return redirect("password_reset_new_password")
#                 else:
#                     messages.error(request, "Incorrect OTP.")

#     return render(request, "apps/password_reset_verify.html")