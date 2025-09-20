# app.py
from flask import Flask, request, jsonify, make_response
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from sqlalchemy.orm import validates
from sqlalchemy import CheckConstraint
from marshmallow import Schema, fields, ValidationError, validate
from datetime import datetime, timezone
import os

app = Flask(__name__)

# Configuration
config_name = os.environ.get('FLASK_ENV', 'development')
if config_name == 'development':
    try:
        from config import DevelopmentConfig
        app.config.from_object(DevelopmentConfig)
    except ImportError:
        # Fallback configuration if config.py doesn't exist
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///workout_app.db'
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        app.config['DEBUG'] = False  # Changed to False to prevent restart issues
elif config_name == 'testing':
    try:
        from config import TestingConfig
        app.config.from_object(TestingConfig)
    except ImportError:
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        app.config['TESTING'] = True
else:
    # Default fallback configuration
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///workout_app.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
migrate = Migrate(app, db)

# ==================== MODELS ====================

class Exercise(db.Model):
    __tablename__ = 'exercises'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    category = db.Column(db.String(50), nullable=False)
    equipment_needed = db.Column(db.Boolean, nullable=False, default=True)
    
    # Relationships
    workout_exercises = db.relationship('WorkoutExercise', back_populates='exercise', cascade='all, delete-orphan')
    
    # Table constraints
    __table_args__ = (
        CheckConstraint('length(name) >= 2', name='name_min_length'),
        CheckConstraint('length(category) >= 2', name='category_min_length'),
    )
    
    # Model validations
    @validates('name')
    def validate_name(self, key, name):
        if not name or len(name.strip()) < 2:
            raise ValueError("Exercise name must be at least 2 characters long")
        return name.strip().title()
    
    @validates('category')
    def validate_category(self, key, category):
        valid_categories = ['Strength', 'Cardio', 'Flexibility', 'Sports', 'Balance']
        if category not in valid_categories:
            raise ValueError(f"Category must be one of: {', '.join(valid_categories)}")
        return category
    
    def __repr__(self):
        return f'<Exercise {self.name}>'

class Workout(db.Model):
    __tablename__ = 'workouts'
    
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, default=datetime.now(timezone.utc).date)
    duration_minutes = db.Column(db.Integer, nullable=False)
    notes = db.Column(db.Text)
    
    # Relationships
    workout_exercises = db.relationship('WorkoutExercise', back_populates='workout', cascade='all, delete-orphan')
    
    # Table constraints
    __table_args__ = (
        CheckConstraint('duration_minutes > 0', name='duration_positive'),
        CheckConstraint('duration_minutes <= 600', name='duration_max_10_hours'),
    )
    
    # Model validations
    @validates('duration_minutes')
    def validate_duration(self, key, duration):
        if duration <= 0:
            raise ValueError("Workout duration must be positive")
        if duration > 600:  # 10 hours max
            raise ValueError("Workout duration cannot exceed 10 hours")
        return duration
    
    @validates('date')
    def validate_date(self, key, date):
        if date > datetime.now(timezone.utc).date():
            raise ValueError("Workout date cannot be in the future")
        return date
    
    def __repr__(self):
        return f'<Workout {self.date} - {self.duration_minutes}min>'

class WorkoutExercise(db.Model):
    __tablename__ = 'workout_exercises'
    
    id = db.Column(db.Integer, primary_key=True)
    workout_id = db.Column(db.Integer, db.ForeignKey('workouts.id'), nullable=False)
    exercise_id = db.Column(db.Integer, db.ForeignKey('exercises.id'), nullable=False)
    reps = db.Column(db.Integer)
    sets = db.Column(db.Integer)
    duration_seconds = db.Column(db.Integer)
    
    # Relationships
    workout = db.relationship('Workout', back_populates='workout_exercises')
    exercise = db.relationship('Exercise', back_populates='workout_exercises')
    
    # Table constraints
    __table_args__ = (
        CheckConstraint('reps IS NULL OR reps > 0', name='reps_positive_or_null'),
        CheckConstraint('sets IS NULL OR sets > 0', name='sets_positive_or_null'),
        CheckConstraint('duration_seconds IS NULL OR duration_seconds > 0', name='duration_positive_or_null'),
        CheckConstraint('(reps IS NOT NULL AND sets IS NOT NULL) OR duration_seconds IS NOT NULL', name='reps_sets_or_duration_required'),
        db.UniqueConstraint('workout_id', 'exercise_id', name='unique_workout_exercise'),
    )
    
    # Model validations
    @validates('reps')
    def validate_reps(self, key, reps):
        if reps is not None and reps <= 0:
            raise ValueError("Reps must be positive if provided")
        return reps
    
    @validates('sets')
    def validate_sets(self, key, sets):
        if sets is not None and sets <= 0:
            raise ValueError("Sets must be positive if provided")
        return sets
    
    @validates('duration_seconds')
    def validate_duration_seconds(self, key, duration):
        if duration is not None and duration <= 0:
            raise ValueError("Duration must be positive if provided")
        return duration
    
    def __repr__(self):
        return f'<WorkoutExercise W:{self.workout_id} E:{self.exercise_id}>'

# ==================== SCHEMAS ====================

class ExerciseSchema(Schema):
    id = fields.Int(dump_only=True)
    name = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    category = fields.Str(required=True, validate=validate.OneOf(['Strength', 'Cardio', 'Flexibility', 'Sports', 'Balance']))
    equipment_needed = fields.Bool(required=True)

class WorkoutExerciseSchema(Schema):
    id = fields.Int(dump_only=True)
    exercise_id = fields.Int(required=True)
    reps = fields.Int(allow_none=True, validate=validate.Range(min=1))
    sets = fields.Int(allow_none=True, validate=validate.Range(min=1))
    duration_seconds = fields.Int(allow_none=True, validate=validate.Range(min=1))
    exercise = fields.Nested(ExerciseSchema, dump_only=True)
    
    def validate_reps_sets_or_duration(self, data, **kwargs):
        reps = data.get('reps')
        sets = data.get('sets')
        duration = data.get('duration_seconds')
        
        if not ((reps is not None and sets is not None) or duration is not None):
            raise ValidationError("Either both reps and sets, or duration_seconds must be provided")

class WorkoutSchema(Schema):
    id = fields.Int(dump_only=True)
    date = fields.Date(required=True)
    duration_minutes = fields.Int(required=True, validate=validate.Range(min=1, max=600))
    notes = fields.Str(allow_none=True)
    workout_exercises = fields.List(fields.Nested(WorkoutExerciseSchema), dump_only=True)
    
    def validate_date_not_future(self, data, **kwargs):
        if data.get('date') and data['date'] > datetime.now(timezone.utc).date():
            raise ValidationError("Workout date cannot be in the future")

# Schema instances
exercise_schema = ExerciseSchema()
exercises_schema = ExerciseSchema(many=True)
workout_schema = WorkoutSchema()
workouts_schema = WorkoutSchema(many=True)
workout_exercise_schema = WorkoutExerciseSchema()

# ==================== ERROR HANDLERS ====================

@app.errorhandler(ValidationError)
def handle_validation_error(e):
    return jsonify({'error': 'Validation failed', 'messages': e.messages}), 400

@app.errorhandler(ValueError)
def handle_value_error(e):
    return jsonify({'error': str(e)}), 400

@app.errorhandler(404)
def handle_not_found(e):
    return jsonify({'error': 'Resource not found'}), 404

@app.errorhandler(500)
def handle_internal_error(e):
    db.session.rollback()
    return jsonify({'error': 'Internal server error'}), 500

# ==================== EXERCISE ENDPOINTS ====================

@app.route('/')
def home():
    """Home endpoint with API information"""
    return jsonify({
        'message': 'Flask SQLAlchemy Workout API',
        'version': '1.0',
        'status': 'running',
        'endpoints': {
            'exercises': {
                'GET /exercises': 'List all exercises',
                'GET /exercises/<id>': 'Get specific exercise with workouts',
                'POST /exercises': 'Create new exercise',
                'DELETE /exercises/<id>': 'Delete exercise'
            },
            'workouts': {
                'GET /workouts': 'List all workouts',
                'GET /workouts/<id>': 'Get specific workout with exercises',
                'POST /workouts': 'Create new workout',
                'DELETE /workouts/<id>': 'Delete workout'
            },
            'workout_exercises': {
                'POST /workouts/<workout_id>/exercises/<exercise_id>/workout_exercises': 'Add exercise to workout'
            }
        },
        'sample_data': {
            'exercises_count': Exercise.query.count(),
            'workouts_count': Workout.query.count(),
            'workout_exercises_count': WorkoutExercise.query.count()
        }
    })

@app.route('/exercises', methods=['GET'])
def get_exercises():
    """List all exercises"""
    exercises = Exercise.query.all()
    return jsonify(exercises_schema.dump(exercises))

@app.route('/exercises/<int:exercise_id>', methods=['GET'])
def get_exercise(exercise_id):
    """Show an exercise with associated workouts"""
    exercise = Exercise.query.get_or_404(exercise_id)
    
    # Get workouts that include this exercise
    workout_exercises = WorkoutExercise.query.filter_by(exercise_id=exercise_id).all()
    workouts = [we.workout for we in workout_exercises]
    
    result = exercise_schema.dump(exercise)
    result['workouts'] = workouts_schema.dump(workouts)
    
    return jsonify(result)

@app.route('/exercises', methods=['POST'])
def create_exercise():
    """Create an exercise"""
    try:
        data = exercise_schema.load(request.json)
    except ValidationError as e:
        return jsonify({'error': 'Validation failed', 'messages': e.messages}), 400
    
    exercise = Exercise(**data)
    
    try:
        db.session.add(exercise)
        db.session.commit()
        return jsonify(exercise_schema.dump(exercise)), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to create exercise', 'message': str(e)}), 400

@app.route('/exercises/<int:exercise_id>', methods=['DELETE'])
def delete_exercise(exercise_id):
    """Delete an exercise"""
    exercise = Exercise.query.get_or_404(exercise_id)
    
    # Check if exercise is used in any workouts
    if exercise.workout_exercises:
        return jsonify({'error': 'Cannot delete exercise that is used in workouts'}), 400
    
    try:
        db.session.delete(exercise)
        db.session.commit()
        return '', 204
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to delete exercise', 'message': str(e)}), 500

# ==================== WORKOUT ENDPOINTS ====================

@app.route('/workouts', methods=['GET'])
def get_workouts():
    """List all workouts"""
    workouts = Workout.query.order_by(Workout.date.desc()).all()
    return jsonify(workouts_schema.dump(workouts))

@app.route('/workouts/<int:workout_id>', methods=['GET'])
def get_workout(workout_id):
    """Show a single workout with its associated exercises"""
    workout = Workout.query.get_or_404(workout_id)
    return jsonify(workout_schema.dump(workout))

@app.route('/workouts', methods=['POST'])
def create_workout():
    """Create a workout"""
    try:
        data = workout_schema.load(request.json)
        workout_schema.validate_date_not_future(data)
    except ValidationError as e:
        return jsonify({'error': 'Validation failed', 'messages': e.messages}), 400
    
    workout = Workout(**data)
    
    try:
        db.session.add(workout)
        db.session.commit()
        return jsonify(workout_schema.dump(workout)), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to create workout', 'message': str(e)}), 400

@app.route('/workouts/<int:workout_id>', methods=['DELETE'])
def delete_workout(workout_id):
    """Delete a workout"""
    workout = Workout.query.get_or_404(workout_id)
    
    try:
        db.session.delete(workout)
        db.session.commit()
        return '', 204
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to delete workout', 'message': str(e)}), 500

# ==================== WORKOUT-EXERCISE ENDPOINTS ====================

@app.route('/workouts/<int:workout_id>/exercises/<int:exercise_id>/workout_exercises', methods=['POST'])
def add_exercise_to_workout(workout_id, exercise_id):
    """Add an exercise to a workout, including reps/sets/duration"""
    # Verify workout and exercise exist
    workout = Workout.query.get_or_404(workout_id)
    exercise = Exercise.query.get_or_404(exercise_id)
    
    # Check if this exercise is already in this workout
    existing = WorkoutExercise.query.filter_by(
        workout_id=workout_id, 
        exercise_id=exercise_id
    ).first()
    
    if existing:
        return jsonify({'error': 'Exercise already added to this workout'}), 400
    
    try:
        data = request.json or {}
        data['exercise_id'] = exercise_id
        
        # Validate schema
        workout_exercise_data = workout_exercise_schema.load(data)
        workout_exercise_schema.validate_reps_sets_or_duration(workout_exercise_data)
        
        workout_exercise = WorkoutExercise(
            workout_id=workout_id,
            **workout_exercise_data
        )
        
        db.session.add(workout_exercise)
        db.session.commit()
        
        return jsonify(workout_exercise_schema.dump(workout_exercise)), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation failed', 'messages': e.messages}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to add exercise to workout', 'message': str(e)}), 400

# ==================== INITIALIZE DATABASE ====================

def create_sample_data():
    """Create sample data for testing - only if database is empty"""
    try:
        # Check if we already have data
        if Exercise.query.first() is not None:
            print("Sample data already exists, skipping creation.")
            return
        
        print("Creating sample data...")
        
        # Sample exercises
        exercises_data = [
            {'name': 'Push-ups', 'category': 'Strength', 'equipment_needed': False},
            {'name': 'Squats', 'category': 'Strength', 'equipment_needed': False},
            {'name': 'Running', 'category': 'Cardio', 'equipment_needed': False},
            {'name': 'Bench Press', 'category': 'Strength', 'equipment_needed': True},
            {'name': 'Yoga Flow', 'category': 'Flexibility', 'equipment_needed': False},
        ]
        
        exercises = []
        for ex_data in exercises_data:
            exercise = Exercise(**ex_data)
            exercises.append(exercise)
            db.session.add(exercise)
        
        # Sample workouts
        from datetime import date, timedelta
        
        workout_data = [
            {'date': date.today() - timedelta(days=1), 'duration_minutes': 45, 'notes': 'Great upper body session'},
            {'date': date.today() - timedelta(days=2), 'duration_minutes': 30, 'notes': 'Quick cardio workout'},
        ]
        
        workouts = []
        for w_data in workout_data:
            workout = Workout(**w_data)
            workouts.append(workout)
            db.session.add(workout)
        
        # Commit exercises and workouts first
        db.session.commit()
        
        # Add sample workout exercises
        workout_exercises_data = [
            {'workout': workouts[0], 'exercise': exercises[0], 'reps': 15, 'sets': 3},
            {'workout': workouts[0], 'exercise': exercises[3], 'reps': 10, 'sets': 3},
            {'workout': workouts[1], 'exercise': exercises[2], 'duration_seconds': 1800},
        ]
        
        for we_data in workout_exercises_data:
            workout_exercise = WorkoutExercise(
                workout_id=we_data['workout'].id,
                exercise_id=we_data['exercise'].id,
                reps=we_data.get('reps'),
                sets=we_data.get('sets'),
                duration_seconds=we_data.get('duration_seconds')
            )
            db.session.add(workout_exercise)
        
        db.session.commit()
        print("Sample data created successfully!")
        
    except Exception as e:
        db.session.rollback()
        print(f"Error creating sample data: {e}")

# ==================== MAIN EXECUTION ====================

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        create_sample_data()
    
    app.run(debug=False, host='127.0.0.1', port=5000)