"""
Views for authentication app.
"""

from rest_framework import status, generics, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from django.db import transaction
from datetime import timedelta
import logging
from django.contrib.auth import get_user_model
import uuid

from .models import User, UserProfile, LoginAttempt, PasswordResetToken
from .serializers import (
    UserRegistrationSerializer, UserLoginSerializer, UserSerializer,
    UserProfileSerializer, EmailVerificationSerializer,
    PasswordResetRequestSerializer, PasswordResetConfirmSerializer,
    ChangePasswordSerializer, LoginAttemptSerializer
)

logger = logging.getLogger(__name__)

User = get_user_model()


class UserRegistrationView(APIView):
    """
    View for user registration with email verification.
    """
    
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        """Handle user registration."""
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            try:
                with transaction.atomic():
                    user = serializer.save()
                    
                    # Send verification email
                    self._send_verification_email(user)
                    
                    logger.info(f"New user registered: {user.email}")
                    
                    return Response({
                        'message': 'Registration successful. Please check your email for verification.',
                        'user_id': user.id
                    }, status=status.HTTP_201_CREATED)
            except Exception as e:
                logger.error(f"Registration failed for {request.data.get('email')}: {str(e)}")
                return Response({
                    'error': 'Registration failed. Please try again.'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def _send_verification_email(self, user):
        """Send email verification link."""
        try:
            # Generate verification token if not exists
            if not user.email_verification_token:
                user.email_verification_token = str(uuid.uuid4())
                user.email_verification_expires = timezone.now() + timedelta(hours=24)
                user.save()
            
            verification_url = f"{settings.FRONTEND_URL}/verify-email/{user.email_verification_token}"
            
            subject = "Verify your EducateTrade Simulator account"
            message = f"""
            Welcome to EducateTrade Simulator!
            
            Please click the following link to verify your email address:
            {verification_url}
            
            This link will expire in 24 hours.
            
            If you didn't create this account, please ignore this email.
            
            Best regards,
            The EducateTrade Team
            """
            
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )
            
            logger.info(f"Verification email sent to {user.email}")
        except Exception as e:
            logger.error(f"Failed to send verification email to {user.email}: {str(e)}")


class UserLoginView(APIView):
    """
    View for user login with JWT token generation.
    """
    
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        """Handle user login."""
        serializer = UserLoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user']
            
            # Update last login
            user.last_login = timezone.now()
            user.save()
            
            # Log login attempt
            self._log_login_attempt(user, request, success=True)
            
            # Generate JWT tokens
            refresh = RefreshToken.for_user(user)
            
            return Response({
                'access_token': str(refresh.access_token),
                'refresh_token': str(refresh),
                'user': UserSerializer(user).data
            }, status=status.HTTP_200_OK)
        
        # Log failed login attempt
        if 'email' in request.data:
            try:
                user = User.objects.get(email=request.data['email'])
                self._log_login_attempt(user, request, success=False)
            except User.DoesNotExist:
                pass
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def _log_login_attempt(self, user, request, success):
        """Log login attempt for security monitoring."""
        try:
            LoginAttempt.objects.create(
                user=user,
                ip_address=self._get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                success=success
            )
        except Exception as e:
            logger.error(f"Failed to log login attempt: {str(e)}")
    
    def _get_client_ip(self, request):
        """Get client IP address."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class EmailVerificationView(APIView):
    """
    View for email verification.
    """
    
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        """Handle email verification."""
        serializer = EmailVerificationSerializer(data=request.data)
        if serializer.is_valid():
            token = serializer.validated_data['token']
            
            try:
                user = User.objects.get(email_verification_token=token)
                user.is_email_verified = True
                user.status = 'active'
                user.email_verification_token = None
                user.email_verification_expires = None
                user.save()
                
                logger.info(f"Email verified for user: {user.email}")
                
                return Response({
                    'message': 'Email verified successfully. You can now log in.'
                }, status=status.HTTP_200_OK)
            except User.DoesNotExist:
                return Response({
                    'error': 'Invalid verification token.'
                }, status=status.HTTP_400_BAD_REQUEST)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class PasswordResetRequestView(APIView):
    """
    View for password reset request.
    """
    
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        """Handle password reset request."""
        serializer = PasswordResetRequestSerializer(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data['email']
            user = User.objects.get(email=email)
            
            # Create reset token
            reset_token = PasswordResetToken.objects.create(
                user=user,
                expires_at=timezone.now() + timedelta(hours=1)
            )
            
            # Send reset email
            self._send_reset_email(user, reset_token)
            
            return Response({
                'message': 'Password reset email sent. Please check your inbox.'
            }, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def _send_reset_email(self, user, reset_token):
        """Send password reset email."""
        try:
            reset_url = f"{settings.FRONTEND_URL}/reset-password/{reset_token.token}"
            
            subject = "Reset your EducateTrade Simulator password"
            message = f"""
            You requested a password reset for your EducateTrade Simulator account.
            
            Click the following link to reset your password:
            {reset_url}
            
            This link will expire in 1 hour.
            
            If you didn't request this reset, please ignore this email.
            
            Best regards,
            The EducateTrade Team
            """
            
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )
            
            logger.info(f"Password reset email sent to {user.email}")
        except Exception as e:
            logger.error(f"Failed to send reset email to {user.email}: {str(e)}")


class PasswordResetConfirmView(APIView):
    """
    View for password reset confirmation.
    """
    
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        """Handle password reset confirmation."""
        serializer = PasswordResetConfirmSerializer(data=request.data)
        if serializer.is_valid():
            token = serializer.validated_data['token']
            new_password = serializer.validated_data['new_password']
            
            try:
                reset_token = PasswordResetToken.objects.get(
                    token=token,
                    used=False
                )
                
                # Update user password
                user = reset_token.user
                user.set_password(new_password)
                user.save()
                
                # Mark token as used
                reset_token.used = True
                reset_token.save()
                
                logger.info(f"Password reset completed for user: {user.email}")
                
                return Response({
                    'message': 'Password reset successfully. You can now log in with your new password.'
                }, status=status.HTTP_200_OK)
            except PasswordResetToken.DoesNotExist:
                return Response({
                    'error': 'Invalid or expired reset token.'
                }, status=status.HTTP_400_BAD_REQUEST)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserProfileView(generics.RetrieveUpdateAPIView):
    """
    View for user profile management.
    """
    
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self):
        """Get user profile."""
        return self.request.user.profile


class ChangePasswordView(APIView):
    """
    View for changing user password.
    """
    
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        """Handle password change."""
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            user = request.user
            new_password = serializer.validated_data['new_password']
            
            user.set_password(new_password)
            user.save()
            
            logger.info(f"Password changed for user: {user.email}")
            
            return Response({
                'message': 'Password changed successfully.'
            }, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginAttemptListView(generics.ListAPIView):
    """
    View for listing user login attempts (for security monitoring).
    """
    
    serializer_class = LoginAttemptSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """Get user's login attempts."""
        return LoginAttempt.objects.filter(user=self.request.user)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def resend_verification_email(request):
    """Resend email verification."""
    user = request.user
    
    if user.is_email_verified:
        return Response({
            'error': 'Email is already verified.'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    # Generate new verification token
    user.email_verification_token = User._meta.get_field('email_verification_token').default()
    user.email_verification_expires = timezone.now() + timedelta(hours=24)
    user.save()
    
    # Send verification email
    try:
        verification_url = f"{settings.FRONTEND_URL}/verify-email/{user.email_verification_token}"
        
        subject = "Verify your EducateTrade Simulator account"
        message = f"""
        Please click the following link to verify your email address:
        {verification_url}
        
        This link will expire in 24 hours.
        
        Best regards,
        The EducateTrade Team
        """
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
        
        logger.info(f"Verification email resent to {user.email}")
        
        return Response({
            'message': 'Verification email sent successfully.'
        }, status=status.HTTP_200_OK)
    except Exception as e:
        logger.error(f"Failed to resend verification email to {user.email}: {str(e)}")
        return Response({
            'error': 'Failed to send verification email. Please try again.'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def user_profile(request):
    """
    Get current user's complete profile information.
    """
    user = request.user
    
    # Get or create user profile
    profile, created = UserProfile.objects.get_or_create(user=user)
    
    # Get user's portfolio (OneToOneField)
    portfolio = getattr(user, 'portfolio', None)
    
    # Calculate total portfolio value
    total_portfolio_value = portfolio.total_value if portfolio else 0
    
    return Response({
        'user': {
            'id': str(user.id),
            'username': user.username,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'full_name': user.get_full_name(),
            'is_email_verified': user.is_email_verified,
            'status': user.status,
            'date_joined': user.date_joined,
            'last_login': user.last_login,
        },
        'profile': {
            'id': str(profile.id),
            'phone_number': profile.phone_number,
            'date_of_birth': profile.date_of_birth,
            'address': profile.address,
            'city': profile.city,
            'country': profile.country,
            'postal_code': profile.postal_code,
            'risk_tolerance': profile.risk_tolerance,
            'investment_goals': profile.investment_goals,
            'experience_level': profile.experience_level,
            'created_at': profile.created_at,
            'updated_at': profile.updated_at,
        },
        'portfolio_summary': {
            'has_portfolio': portfolio is not None,
            'total_value': total_portfolio_value,
        }
    }) 