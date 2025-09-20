#!/usr/bin/env python3

import os
import sys
from app import app, db

def create_database():
    """Create database tables"""
    with app.app_context():
        print("Creating database tables...")
        db.create_all()
        print("Database tables created successfully!")

def seed_database():
    """Seed database with sample data"""
    try:
        from seed import seed_data
        seed_data()
    except ImportError:
        print("Seed file not found. Creating basic tables only.")
        create_database()

def run_tests():
    """Run the test suite"""
    try:
        import unittest
        from test_app import WorkoutAPITestCase
        
        print("Running test suite...")
        suite = unittest.TestLoader().loadTestsFromTestCase(WorkoutAPITestCase)
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        
        if result.wasSuccessful():
            print("\nAll tests passed!")
            return True
        else:
            print(f"\nTests failed: {len(result.failures)} failures, {len(result.errors)} errors")
            return False
            
    except ImportError as e:
        print(f"Could not run tests: {e}")
        return False

def main():
    """Main entry point"""
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == 'init':
            create_database()
        elif command == 'seed':
            seed_database()
        elif command == 'test':
            if not run_tests():
                sys.exit(1)
        elif command == 'dev':
            os.environ['FLASK_ENV'] = 'development'
            print("Starting development server...")
            app.run(debug=True, host='0.0.0.0', port=5000)
        else:
            print(f"Unknown command: {command}")
            print("Available commands: init, seed, test, dev")
            sys.exit(1)
    else:
        print("Flask SQLAlchemy Workout Application")
        print("=====================================")
        print()
        print("Available commands:")
        print("  python run.py init  - Create database tables")
        print("  python run.py seed  - Seed database with sample data")
        print("  python run.py test  - Run test suite")
        print("  python run.py dev   - Start development server")
        print()
        print("Or run directly with: python app.py")

if __name__ == '__main__':
    main()
    