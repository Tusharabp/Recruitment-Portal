import sqlite3
import os

# Database migration script to add required_skills column
def migrate_database():
    db_path = os.path.join('instance', 'recruitment.db')
    
    if not os.path.exists(db_path):
        print("Database not found. Please run the app first to create the database.")
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Check if column already exists
        cursor.execute("PRAGMA table_info(recruiter)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'required_skills' not in columns:
            # Add the required_skills column
            cursor.execute("ALTER TABLE recruiter ADD COLUMN required_skills TEXT")
            print("Added required_skills column to recruiter table")
        else:
            print("required_skills column already exists")
        
        conn.commit()
        print("Database migration completed successfully!")
        
    except Exception as e:
        print(f"Migration failed: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    migrate_database()