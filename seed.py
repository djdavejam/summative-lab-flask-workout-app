#!/usr/bin/env python3

from app import app, db, Exercise, Workout, WorkoutExercise
from datetime import date, timedelta

def seed_data():
    """Create comprehensive seed data for testing"""
    
    with app.app_context():
        # Clear existing data
        print("Clearing existing data...")
        WorkoutExercise.query.delete()
        Workout.query.delete()
        Exercise.query.delete()
        db.session.commit()
        
        # Create exercises
        print("Creating exercises...")
        exercises_data = [
            {'name': 'Push-ups', 'category': 'Strength', 'equipment_needed': False},
            {'name': 'Pull-ups', 'category': 'Strength', 'equipment_needed': True},
            {'name': 'Squats', 'category': 'Strength', 'equipment_needed': False},
            {'name': 'Deadlifts', 'category': 'Strength', 'equipment_needed': True},
            {'name': 'Bench Press', 'category': 'Strength', 'equipment_needed': True},
            {'name': 'Running', 'category': 'Cardio', 'equipment_needed': False},
            {'name': 'Cycling', 'category': 'Cardio', 'equipment_needed': True},
            {'name': 'Jump Rope', 'category': 'Cardio', 'equipment_needed': True},
            {'name': 'Yoga Flow', 'category': 'Flexibility', 'equipment_needed': False},
            {'name': 'Stretching', 'category': 'Flexibility', 'equipment_needed': False},
            {'name': 'Basketball', 'category': 'Sports', 'equipment_needed': True},
            {'name': 'Tennis', 'category': 'Sports', 'equipment_needed': True},
            {'name': 'Plank', 'category': 'Balance', 'equipment_needed': False},
            {'name': 'Single Leg Stand', 'category': 'Balance', 'equipment_needed': False},
        ]
        
        exercises = []
        for ex_data in exercises_data:
            exercise = Exercise(**ex_data)
            exercises.append(exercise)
            db.session.add(exercise)
        
        db.session.commit()
        print(f"Created {len(exercises)} exercises")
        
        # Create workouts
        print("Creating workouts...")
        workout_data = [
            {
                'date': date.today() - timedelta(days=7), 
                'duration_minutes': 60, 
                'notes': 'Full body strength training session'
            },
            {
                'date': date.today() - timedelta(days=5), 
                'duration_minutes': 30, 
                'notes': 'Quick cardio session'
            },
            {
                'date': date.today() - timedelta(days=3), 
                'duration_minutes': 45, 
                'notes': 'Upper body focus'
            },
            {
                'date': date.today() - timedelta(days=1), 
                'duration_minutes': 20, 
                'notes': 'Flexibility and balance'
            },
        ]
        
        workouts = []
        for w_data in workout_data:
            workout = Workout(**w_data)
            workouts.append(workout)
            db.session.add(workout)
        
        db.session.commit()
        print(f"Created {len(workouts)} workouts")
        
        # Create workout exercises relationships
        print("Creating workout-exercise relationships...")
        workout_exercises_data = [
            # Workout 1: Full body strength
            {'workout_idx': 0, 'exercise_name': 'Squats', 'reps': 12, 'sets': 3},
            {'workout_idx': 0, 'exercise_name': 'Push-ups', 'reps': 15, 'sets': 3},
            {'workout_idx': 0, 'exercise_name': 'Deadlifts', 'reps': 8, 'sets': 3},
            {'workout_idx': 0, 'exercise_name': 'Pull-ups', 'reps': 6, 'sets': 3},
            
            # Workout 2: Cardio
            {'workout_idx': 1, 'exercise_name': 'Running', 'duration_seconds': 1200},
            {'workout_idx': 1, 'exercise_name': 'Jump Rope', 'duration_seconds': 600},
            
            # Workout 3: Upper body
            {'workout_idx': 2, 'exercise_name': 'Bench Press', 'reps': 10, 'sets': 4},
            {'workout_idx': 2, 'exercise_name': 'Push-ups', 'reps': 20, 'sets': 3},
            {'workout_idx': 2, 'exercise_name': 'Pull-ups', 'reps': 8, 'sets': 3},
            
            # Workout 4: Flexibility and balance
            {'workout_idx': 3, 'exercise_name': 'Yoga Flow', 'duration_seconds': 900},
            {'workout_idx': 3, 'exercise_name': 'Plank', 'duration_seconds': 60, 'sets': 3},
            {'workout_idx': 3, 'exercise_name': 'Single Leg Stand', 'duration_seconds': 30, 'sets': 6},
        ]
        
        for we_data in workout_exercises_data:
            workout = workouts[we_data['workout_idx']]
            exercise = next(e for e in exercises if e.name == we_data['exercise_name'])
            
            workout_exercise = WorkoutExercise(
                workout_id=workout.id,
                exercise_id=exercise.id,
                reps=we_data.get('reps'),
                sets=we_data.get('sets'),
                duration_seconds=we_data.get('duration_seconds')
            )
            db.session.add(workout_exercise)
        
        db.session.commit()
        print(f"Created {len(workout_exercises_data)} workout-exercise relationships")
        
        print("\nSeed data created successfully!")
        print("\n=== Summary ===")
        print(f"Exercises: {Exercise.query.count()}")
        print(f"Workouts: {Workout.query.count()}")
        print(f"Workout-Exercise relationships: {WorkoutExercise.query.count()}")

if __name__ == '__main__':
    seed_data()