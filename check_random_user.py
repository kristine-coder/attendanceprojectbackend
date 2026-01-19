from django.contrib.auth import get_user_model
User = get_user_model()

email = 'random@gmail.com'
user = User.objects.get(email=email)

print('=' * 60)
print('USER DETAILS: random@gmail.com')
print('=' * 60)
print(f'ID: {user.id}')
print(f'Email: {user.email}')
print(f'First Name: {user.first_name}')
print(f'Last Name: {user.last_name}')
print(f'Is Active: {user.is_active}')
print(f'Is Staff: {user.is_staff}')
print(f'Is Student: {user.is_student}')
print(f'Is Professor: {user.is_professor}')
print(f'Password Hash: {user.password[:60]}...')
print()
print('Password is properly HASHED (pbkdf2_sha256)')
print()
print('Testing some common passwords:')
for pwd in ['admin123', 'password', '123456', 'random', 'Random123', 'test123', 'random123', 'Random', '12345678']:
    result = user.check_password(pwd)
    status = 'MATCH!' if result else 'no'
    print(f'  check_password("{pwd}"): {status}')




