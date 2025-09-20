# Flask SQLAlchemy Workout Application Backend

A comprehensive REST API backend for a workout tracking application built with Flask, SQLAlchemy, and Marshmallow.

## Features

- **Complete CRUD operations** for workouts and exercises
- **Robust data relationships** with proper foreign keys and constraints
- **Comprehensive validations** at database, model, and schema levels
- **Professional error handling** with meaningful error messages
- **RESTful API design** following industry standards
- **Data serialization** with Marshmallow schemas
- **Database migrations** support with Flask-Migrate

## Project Structure

```
workout-backend/
├── app.py              # Main application file
├── requirements.txt    # Python dependencies
├── seed.py            # Database seeding script
└── README.md          # This file
```

## Models & Relationships

### Exercise
- `id` (Primary Key)
- `name` (String, required, unique)
- `category` (String, required - Strength/Cardio/Flexibility/Sports/Balance)
- `equipment_needed` (Boolean, required)

### Workout
- `id` (Primary Key)
- `date` (Date, required)
- `duration_minutes` (Integer, required, 1-600)
- `notes` (Text, optional)

### WorkoutExercise (Join Table)
- `id` (Primary Key)
- `workout_id` (Foreign Key to Workout)
- `exercise_id` (Foreign Key to Exercise)
- `reps` (Integer, optional)
- `sets` (Integer, optional)
- `duration_seconds` (Integer, optional)

**Relationship Rules:**
- A WorkoutExercise must have either (reps AND sets) OR duration_seconds
- Each workout-exercise combination must be unique
- Exercises can be reused across multiple workouts
- Deleting a workout removes all associated workout-exercise relationships

## Database Constraints

### Table Constraints
- Exercise names must be at least 2 characters
- Categories must be from predefined list
- Workout duration must be positive and ≤ 600 minutes
- Workout dates cannot be in the future
- Reps, sets, and duration must be positive if provided

### Model Validations
- Exercise names are automatically title-cased
- Category validation against allowed values
- Date validation prevents future dates
- Comprehensive constraint enforcement

## API Endpoints

### Exercises
- `GET /exercises` - List all exercises
- `GET /exercises/<id>` - Get exercise with associated workouts
- `POST /exercises` - Create new exercise
- `DELETE /exercises/<id>` - Delete exercise (only if not used in workouts)

### Workouts
- `GET /workouts` - List all workouts (ordered by date desc)
- `GET /workouts/<id>` - Get workout with associated exercises
- `POST /workouts` - Create new workout
- `DELETE /workouts/<id>` - Delete workout and associated relationships

### Workout-Exercise Relationships
- `POST /workouts/<workout_id>/exercises/<exercise_id>/workout_exercises` - Add exercise to workout

## Installation & Setup

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Initialize the database:**
   ```bash
   python app.py
   ```

3. **Seed with sample data:**
   ```bash
   python seed.py
   ```

4. **Run the application:**
   ```bash
   python app.py
   ```

The API will be available at `http://localhost:5000`

## Usage Examples

### Create an Exercise
```bash
curl -X POST http://localhost:5000/exercises \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Burpees",
    "category": "Cardio",
    "equipment_needed": false
  }'
```

### Create a Workout
```bash
curl -X POST http://localhost:5000/workouts \
  -H "Content-Type: application/json" \
  -d '{
    "date": "2024-01-15",
    "duration_minutes": 45,
    "notes": "High intensity session"
  }'
```

### Add Exercise to Workout
```bash
curl -X POST http://localhost:5000/workouts/1/exercises/1/workout_exercises \
  -H "Content-Type: application/json" \
  -d '{
    "reps": 15,
    "sets": 3
  }'
```

## Validation Features

### Schema Validations
- Required field enforcement
- Data type validation
- Range constraints (e.g., duration 1-600 minutes)
- Custom business rule validation

### Model Validations
- Automatic data cleaning (title case names)
- Cross-field validation (reps/sets or duration)
- Relationship integrity enforcement

### Database Constraints
- Primary key and foreign key relationships
- Unique constraints
- Check constraints for data integrity
- Cascade delete for proper cleanup

## Error Handling

The API provides comprehensive error handling with appropriate HTTP status codes:

- `400 Bad Request` - Validation errors, constraint violations
- `404 Not Found` - Resource not found
- `500 Internal Server Error` - Server errors with automatic rollback

All errors include descriptive JSON responses with specific error messages.

## Database Migration Support

The application includes Flask-Migrate for database schema management:

```bash
# Initialize migrations (first time only)
flask db init

# Create a migration
flask db migrate -m "Add new constraint"

# Apply migrations
flask db upgrade
```