from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from rest_framework import serializers


class RegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ('username', 'password')

class LoginSerializer(serializers.ModelSerializer):
    username = serializers.CharField(read_only=True)
    password = serializers.CharField(write_only=True)
    def validate(self, data):
        username = data.get('username')
        password = data.get('password')

        if username and password:
            user = authenticate(username=username, password=password)

            if not user:
                raise serializers.ValidationError("нет пользователя с таким именем")
            if not user.check_password(password):
                raise serializers.ValidationError("Неверный пароль")
            if not user.is_active:
                raise serializers.ValidationError("пользователь деактивирован")
        else:
            raise serializers.ValidationError("Должны быть аполнены оба поля")
        data['user'] = user
        return data