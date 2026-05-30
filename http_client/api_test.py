#!/usr/bin/env python3
import os
import sys
import django

sys.path.insert(0, '/home/s103/gitlab/s103/tasktracker')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tasktracker_proj.settings')
django.setup()

from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from app.models import Profile, UserStats, Team, TeamMember

User = get_user_model()


def create_user():
    user, created = User.objects.get_or_create(username='root')
    if created:
        user.set_password('root')
        user.save()
        print("[OK] User 'root' created")
    
    profile, created = Profile.objects.get_or_create(user=user)
    if created:
        print("[OK] Profile created for 'root'")
    
    # Create team and membership
    team, created = Team.objects.get_or_create(name="root_team", owner=user)
    if created:
        print("[OK] Team created for 'root'")
    
    membership, created = TeamMember.objects.get_or_create(user=user, team=team)
    if created:
        print("[OK] TeamMember created for 'root'")
    
    # Ensure stats exist
    stats, created = UserStats.objects.get_or_create(user=membership)
    if created:
        print("[OK] UserStats created for 'root'")
    
    # Create token
    token, created = Token.objects.get_or_create(user=user)
    if created:
        print("[OK] Token created for 'root'")
    
    print(f"User: root, password: root, token: {token.key}")
    print(f"Profile coins: {profile.coins}")
    print(f"UserStats XP: {stats.xp}, Level: {stats.level}")


def run_api_tests():
    from rest_framework.test import APIClient
    from app.serializers import ProfileSerializer, UserStatsSerializer
    
    user = User.objects.get(username='root')
    token = Token.objects.get(user=user)
    profile = user.profile
    membership = user.team_memberships.first()
    stats = UserStats.objects.get(user=membership)
    
    client = APIClient()
    client.force_authenticate(user=user, token=token)
    
    print("\n" + "=" * 50)
    print("API TESTS")
    print("=" * 50)
    
    # Test 1: Check auth
    response = client.get('/api/auth/check/')
    print(f"\n[TEST 1] Check auth: {response.status_code}")
    
    # Test 2: Get profile
    response = client.get('/api/users/profile/')
    print(f"[TEST 2] Get profile: {response.status_code}")
    print(f"    Data: {response.json()}")
    
    # Test 3: Update profile
    response = client.patch('/api/users/profile/', {'bio': 'Test user bio'})
    print(f"[TEST 3] Update profile: {response.status_code}")
    
    # Test 4: Get profile after update
    response = client.get('/api/users/profile/')
    print(f"[TEST 4] Get profile after update: {response.status_code}")
    print(f"    Data: {response.json()}")
    
    # Test 5: Add XP coins
    response = client.post('/api/users/coins/', {'amount': 50})
    print(f"[TEST 5] Add XP coins: {response.status_code}")
    print(f"    Data: {response.json()}")
    
    # Test 6: Add profile coins
    response = client.post('/api/users/coins/profile/', {'amount': 100})
    print(f"[TEST 6] Add profile coins: {response.status_code}")
    print(f"    Data: {response.json()}")
    profile.refresh_from_db()
    print(f"    Profile coins now: {profile.coins}")
    
    # Test 7: Get stats
    response = client.get('/api/users/stats/')
    print(f"[TEST 7] Get stats: {response.status_code}")
    print(f"    Data: {response.json()}")
    
    # Test 8: Final profile check
    response = client.get('/api/users/profile/')
    print(f"[TEST 8] Final profile check: {response.status_code}")
    print(f"    Data: {response.json()}")
    
    print("\n" + "=" * 50)
    print("All tests completed!")
    print("=" * 50)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == 'create':
        create_user()
    else:
        run_api_tests()