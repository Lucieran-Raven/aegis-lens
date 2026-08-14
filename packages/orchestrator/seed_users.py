"""
Seed default HR user for development/testing.
"""
import asyncio
import bcrypt
from src.orchestrator.database import PostgreSQLManager

async def seed_admin_user():
    db = PostgreSQLManager(
        host='localhost',
        port=5432,
        database='aegis',
        user='aegis',
        password='aegis_dev_password'
    )
    await db.connect()
    
    # Create default Admin user
    password = 'admin_password_123'
    user_id = await db.create_user(
        email='admin@aegislens.example.com',
        password=password,
        full_name='System Administrator',
        role='admin'
    )
    
    if user_id:
        print(f"[OK] Admin user created: admin@aegislens.example.com / {password}")
        print(f"  User ID: {user_id}")
    else:
        print("[FAIL] Failed to create Admin user")
    
    await db.disconnect()

async def seed_hr_user():
    db = PostgreSQLManager(
        host='localhost',
        port=5432,
        database='aegis',
        user='aegis',
        password='aegis_dev_password'
    )
    await db.connect()
    
    # Create default HR user
    password = 'hr_password_123'
    user_id = await db.create_user(
        email='hr@aegislens.example.com',
        password=password,
        full_name='HR Admin User',
        role='hr'
    )
    
    if user_id:
        print(f"[OK] HR user created: hr@aegislens.example.com / {password}")
        print(f"  User ID: {user_id}")
    else:
        print("[FAIL] Failed to create HR user")
    
    await db.disconnect()

async def seed_all_users():
    print("Seeding admin user...")
    await seed_admin_user()
    print("\nSeeding HR user...")
    await seed_hr_user()
    print("\n[OK] All users seeded successfully")

if __name__ == '__main__':
    asyncio.run(seed_all_users())
