import hashlib
import logging
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
import json

logger = logging.getLogger(__name__)

@csrf_exempt
@require_http_methods(["POST"])
def register_user(request):
    """Register a new user - converted from Lambda register_user function"""
    try:
        body = json.loads(request.body)
        
        if 'username' not in body or 'password' not in body:
            return JsonResponse({"error": "'username' and 'password' are required."}, status=400)
        
        username = body['username']
        password = body['password']
        
        # TODO: migrate to Django ORM - check if user exists
        # existing_user = User.objects.filter(username=username).first()
        # if existing_user:
        #     return JsonResponse({"error": "Username already registered."}, status=400)
        
        # TODO: migrate to Django ORM - create user
        # hashed_password = hashlib.sha256(password.encode()).hexdigest()
        # User.objects.create(username=username, password=hashed_password)
        
        logger.info(f"New user registered: {username}")
        return JsonResponse({"message": "User registered successfully."})
        
    except Exception as e:
        logger.error(f"Error registering user: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def login_user(request):
    """User login - converted from Lambda login_user function"""
    try:
        body = json.loads(request.body)
        
        if 'username' not in body or 'password' not in body:
            return JsonResponse({"error": "'username' and 'password' are required."}, status=400)
        
        username = body['username']
        password = body['password']
        
        # Admin check
        if username == "admin":
            if str(password) == "37773":
                logger.info("Admin logged in: admin")
                return JsonResponse({"message": "Admin logged in successfully."})
            else:
                return JsonResponse({"error": "Wrong admin credentials."}, status=401)
        
        # TODO: migrate to Django ORM
        # user = User.objects.filter(username=username).first()
        # if not user:
        #     return JsonResponse({"error": "Invalid username or password."}, status=401)
        
        # hashed_input_password = hashlib.sha256(password.encode()).hexdigest()
        # if hashed_input_password != user.password:
        #     return JsonResponse({"error": "Invalid username or password."}, status=401)
        
        logger.info(f"User logged in: {username}")
        return JsonResponse({"message": "Login successful."})
        
    except Exception as e:
        logger.error(f"Error logging in user: {e}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def admin_view_users(request):
    """Admin view all users - converted from Lambda admin_view_users function"""
    try:
        body = json.loads(request.body)
        
        # Admin auth check
        if not (body.get('username') == 'admin' and body.get('password') == '37773'):
            return JsonResponse({"error": "Unauthorized: Admin credentials required."}, status=403)
        
        # TODO: migrate to Django ORM
        # users = list(User.objects.all().values())
        # return JsonResponse(users, safe=False)
        
        logger.info("Admin viewed all users.")
        return JsonResponse([])  # Placeholder
        
    except Exception as e:
        logger.error(f"Error in admin_view_users: {str(e)}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def admin_update_user(request):
    """Admin update user - converted from Lambda admin_update_user function"""
    try:
        body = json.loads(request.body)
        
        # Admin auth check
        if not (body.get('username') == 'admin' and body.get('password') == '37773'):
            return JsonResponse({"error": "Unauthorized: Admin credentials required."}, status=403)
        
        if 'username_to_update' not in body:
            return JsonResponse({"error": "'username_to_update' is required"}, status=400)
        
        username_to_update = body['username_to_update']
        new_password = body.get('new_password')
        
        # TODO: migrate to Django ORM
        # user = User.objects.filter(username=username_to_update).first()
        # if not user:
        #     return JsonResponse({"error": f"User '{username_to_update}' not found."}, status=404)
        
        # if new_password:
        #     hashed_password = hashlib.sha256(new_password.encode()).hexdigest()
        #     user.password = hashed_password
        #     user.save()
        
        logger.info(f"Admin updated user '{username_to_update}'.")
        return JsonResponse({"message": f"User '{username_to_update}' updated successfully."})
        
    except Exception as e:
        logger.error(f"Error in admin_update_user: {str(e)}")
        return JsonResponse({"error": f"Internal error: {str(e)}"}, status=500)