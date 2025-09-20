#!/usr/bin/env python3

import unittest
import json
import sys
import os
from datetime import date, timedelta

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from app import app, db, Exercise, Workout, WorkoutExercise
except ImportError as e:
    print(f"Import error: {e}")
    print("Make sure app.py is in the same directory and all dependencies are installed")
    print("Run this command first: pip install Flask Flask-SQLAlchemy Flask-Migrate marshmallow")
    sys.exit(1)

class WorkoutAPITestCase(unittest.TestCase):
    """Test cases for the Workout API"""
    
    def setUp(self):
        """Set up test environment"""
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        self.client = app.test_client()
        self.app_context = app.app_context()
        self.app_context.push()
        
        db.create_all()
        self.create_test_data()
    
    def tearDown(self):
        """Clean up after tests"""
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
    
    def create_test_data(self):
        """Create test data"""
        # Create test exercises
        self.exercise1 = Exercise(
            name='Push-ups',
            category='Strength',
            equipment_needed=False
        )
        self.exercise2 = Exercise(
            name='Running',
            category='Cardio',
            equipment_needed=False
        )
        
        db.session.add(self.exercise1)
        db.session.add(self.exercise2)
        
        # Create test workout
        self.workout1 = Workout(
            date=date.today() - timedelta(days=1),
            duration_minutes=45,
            notes='Test workout'
        )
        
        db.session.add(self.workout1)
        db.session.commit()
        
        # Create workout-exercise relationship
        self.workout_exercise1 = WorkoutExercise(
            workout_id=self.workout1.id,
            exercise_id=self.exercise1.id,
            reps=15,
            sets=3
        )
        
        db.session.add(self.workout_exercise1)
        db.session.commit()
    
    # ==================== EXERCISE TESTS ====================
    
    def test_get_exercises(self):
        """Test getting all exercises"""
        response = self.client.get('/exercises')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertEqual(len(data), 2)
        # Updated to match the title case formatting from the model
        self.assertEqual(data[0]['name'], 'Push-Ups')
    
    def test_get_exercise_by_id(self):
        """Test getting a specific exercise"""
        response = self.client.get(f'/exercises/{self.exercise1.id}')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertEqual(data['name'], 'Push-Ups')  # Updated to match title case
        self.assertEqual(data['category'], 'Strength')
        self.assertIn('workouts', data)
    
    def test_create_exercise_valid(self):
        """Test creating a valid exercise"""
        exercise_data = {
            'name': 'Squats',
            'category': 'Strength',
            'equipment_needed': False
        }
        
        response = self.client.post('/exercises',
                                  data=json.dumps(exercise_data),
                                  content_type='application/json')
        
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertEqual(data['name'], 'Squats')
    
    def test_create_exercise_invalid_category(self):
        """Test creating exercise with invalid category"""
        exercise_data = {
            'name': 'Invalid Exercise',
            'category': 'InvalidCategory',
            'equipment_needed': False
        }
        
        response = self.client.post('/exercises',
                                  data=json.dumps(exercise_data),
                                  content_type='application/json')
        
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('error', data)
    
    def test_create_exercise_short_name(self):
        """Test creating exercise with name too short"""
        exercise_data = {
            'name': 'A',
            'category': 'Strength',
            'equipment_needed': False
        }
        
        response = self.client.post('/exercises',
                                  data=json.dumps(exercise_data),
                                  content_type='application/json')
        
        self.assertEqual(response.status_code, 400)
    
    def test_delete_exercise_unused(self):
        """Test deleting an exercise not used in workouts"""
        response = self.client.delete(f'/exercises/{self.exercise2.id}')
        self.assertEqual(response.status_code, 204)
    
    def test_delete_exercise_in_use(self):
        """Test deleting an exercise that's used in workouts"""
        response = self.client.delete(f'/exercises/{self.exercise1.id}')
        self.assertEqual(response.status_code, 400)
        
        data = json.loads(response.data)
        self.assertIn('Cannot delete exercise', data['error'])
    
    # ==================== WORKOUT TESTS ====================
    
    def test_get_workouts(self):
        """Test getting all workouts"""
        response = self.client.get('/workouts')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['duration_minutes'], 45)
    
    def test_get_workout_by_id(self):
        """Test getting a specific workout"""
        response = self.client.get(f'/workouts/{self.workout1.id}')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertEqual(data['duration_minutes'], 45)
        self.assertIn('workout_exercises', data)
        self.assertEqual(len(data['workout_exercises']), 1)
    
    def test_create_workout_valid(self):
        """Test creating a valid workout"""
        workout_data = {
            'date': str(date.today() - timedelta(days=2)),
            'duration_minutes': 30,
            'notes': 'Quick session'
        }
        
        response = self.client.post('/workouts',
                                  data=json.dumps(workout_data),
                                  content_type='application/json')
        
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertEqual(data['duration_minutes'], 30)
    
    def test_create_workout_future_date(self):
        """Test creating workout with future date"""
        workout_data = {
            'date': str(date.today() + timedelta(days=1)),
            'duration_minutes': 30,
            'notes': 'Future workout'
        }
        
        response = self.client.post('/workouts',
                                  data=json.dumps(workout_data),
                                  content_type='application/json')
        
        self.assertEqual(response.status_code, 400)
    
    def test_create_workout_invalid_duration(self):
        """Test creating workout with invalid duration"""
        workout_data = {
            'date': str(date.today()),
            'duration_minutes': -5,
            'notes': 'Invalid duration'
        }
        
        response = self.client.post('/workouts',
                                  data=json.dumps(workout_data),
                                  content_type='application/json')
        
        self.assertEqual(response.status_code, 400)
    
    def test_delete_workout(self):
        """Test deleting a workout"""
        response = self.client.delete(f'/workouts/{self.workout1.id}')
        self.assertEqual(response.status_code, 204)
        
        # Verify workout is deleted
        response = self.client.get(f'/workouts/{self.workout1.id}')
        self.assertEqual(response.status_code, 404)
    
    # ==================== WORKOUT-EXERCISE TESTS ====================
    
    def test_add_exercise_to_workout_with_reps_sets(self):
        """Test adding exercise to workout with reps and sets"""
        workout_exercise_data = {
            'reps': 20,
            'sets': 4
        }
        
        response = self.client.post(
            f'/workouts/{self.workout1.id}/exercises/{self.exercise2.id}/workout_exercises',
            data=json.dumps(workout_exercise_data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertEqual(data['reps'], 20)
        self.assertEqual(data['sets'], 4)
    
    def test_add_exercise_to_workout_with_duration(self):
        """Test adding exercise to workout with duration"""
        # Create new workout for this test
        workout_data = {
            'date': str(date.today() - timedelta(days=3)),
            'duration_minutes': 25,
            'notes': 'Cardio session'
        }
        
        workout_response = self.client.post('/workouts',
                                           data=json.dumps(workout_data),
                                           content_type='application/json')
        
        workout_id = json.loads(workout_response.data)['id']
        
        workout_exercise_data = {
            'duration_seconds': 1800  # 30 minutes
        }
        
        response = self.client.post(
            f'/workouts/{workout_id}/exercises/{self.exercise2.id}/workout_exercises',
            data=json.dumps(workout_exercise_data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertEqual(data['duration_seconds'], 1800)
    
    def test_add_exercise_duplicate(self):
        """Test adding the same exercise to a workout twice"""
        workout_exercise_data = {
            'reps': 10,
            'sets': 2
        }
        
        response = self.client.post(
            f'/workouts/{self.workout1.id}/exercises/{self.exercise1.id}/workout_exercises',
            data=json.dumps(workout_exercise_data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('already added', data['error'])
    
    def test_add_exercise_missing_reps_sets_duration(self):
        """Test adding exercise without required reps/sets or duration"""
        workout_exercise_data = {
            'reps': 10
            # Missing sets and duration_seconds
        }
        
        response = self.client.post(
            f'/workouts/{self.workout1.id}/exercises/{self.exercise2.id}/workout_exercises',
            data=json.dumps(workout_exercise_data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
    
    def test_add_exercise_nonexistent_workout(self):
        """Test adding exercise to non-existent workout"""
        workout_exercise_data = {
            'reps': 10,
            'sets': 3
        }
        
        response = self.client.post(
            f'/workouts/999/exercises/{self.exercise2.id}/workout_exercises',
            data=json.dumps(workout_exercise_data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 404)
    
    def test_add_nonexistent_exercise_to_workout(self):
        """Test adding non-existent exercise to workout"""
        workout_exercise_data = {
            'reps': 10,
            'sets': 3
        }
        
        response = self.client.post(
            f'/workouts/{self.workout1.id}/exercises/999/workout_exercises',
            data=json.dumps(workout_exercise_data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 404)

    # ==================== VALIDATION TESTS ====================
    
    def test_model_validations_exercise(self):
        """Test Exercise model validations"""
        # Test name validation - expect ValueError
        try:
            exercise = Exercise(name='', category='Strength', equipment_needed=False)
            db.session.add(exercise)
            db.session.commit()
            self.fail("Expected ValueError for empty name")
        except ValueError as e:
            self.assertIn("Exercise name must be at least 2 characters long", str(e))
        
        db.session.rollback()
        
        # Test category validation - expect ValueError
        try:
            exercise = Exercise(name='Test Exercise', category='InvalidCategory', equipment_needed=False)
            db.session.add(exercise)
            db.session.commit()
            self.fail("Expected ValueError for invalid category")
        except ValueError as e:
            self.assertIn("Category must be one of", str(e))
        
        db.session.rollback()
    
    def test_model_validations_workout(self):
        """Test Workout model validations"""
        # Test negative duration - expect ValueError
        try:
            workout = Workout(
                date=date.today(),
                duration_minutes=-10,
                notes='Invalid workout'
            )
            db.session.add(workout)
            db.session.commit()
            self.fail("Expected ValueError for negative duration")
        except ValueError as e:
            self.assertIn("Workout duration must be positive", str(e))
        
        db.session.rollback()
        
        # Test future date - expect ValueError
        try:
            workout = Workout(
                date=date.today() + timedelta(days=1),
                duration_minutes=30,
                notes='Future workout'
            )
            db.session.add(workout)
            db.session.commit()
            self.fail("Expected ValueError for future date")
        except ValueError as e:
            self.assertIn("Workout date cannot be in the future", str(e))
        
        db.session.rollback()

if __name__ == '__main__':
    unittest.main()