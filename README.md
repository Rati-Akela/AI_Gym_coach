# AI Gym Coach

An AI-powered virtual fitness coach that uses **computer vision and pose estimation** to analyze workout movements, count repetitions, and provide real-time voice feedback to help users perform exercises with better form.

## Overview

**AI Gym Coach** is an interactive fitness application designed to act as a virtual personal trainer. Users can log in, select a workout routine, and perform exercises such as **squats, push-ups, and leg exercises** while the system analyzes their body movements through a camera.

The application uses **AI-based pose detection** to identify body landmarks, evaluate movement patterns, count repetitions, and provide proactive coaching feedback.

## Key Features

* **Real-Time Pose Detection** – Detects and tracks body landmarks during workouts.
* **Automatic Rep Counting** – Counts exercise repetitions based on body movement and joint positions.
* **Exercise Recognition** – Supports multiple workout exercises such as squats, push-ups, and leg exercises.
* **Form Analysis** – Evaluates body positioning during exercise movements.
* **AI Voice Coaching** – Provides real-time audio feedback and workout instructions.
* **Personalized Workout Setup** – Allows users to select exercises and configure workout routines.
* **User Authentication** – Provides login-based access to the application.
* **Workout History** – Stores previous workout activity and performance data.
* **Interactive Dashboard** – Displays workout progress and exercise information.

## AI & Computer Vision Concepts

The project applies several AI and computer vision concepts:

* Computer Vision
* Human Pose Estimation
* Body Landmark Detection
* Joint Angle Calculation
* Motion Analysis
* Real-Time Video Processing
* Rule-Based Movement Classification
* Automated Rep Counting
* AI-Based Voice Feedback

## 🛠️ Tech Stack

| Category        | Technologies                |
| --------------- | --------------------------- |
| Language        | Python                      |
| Computer Vision | OpenCV                      |
| Pose Estimation | MediaPipe                   |
| Frontend        | Streamlit                   |
| Data Processing | NumPy, Pandas               |
| Voice Feedback  | Text-to-Speech              |
| Database        | SQLite / Connected Database |
| Development     | VS Code, Git, GitHub        |

## How It Works

```text
User Login
    ↓
Select Workout Routine
    ↓
Start Camera
    ↓
Detect Human Body
    ↓
Extract Pose Landmarks
    ↓
Calculate Joint Positions / Angles
    ↓
Analyze Exercise Movement
    ↓
Count Repetitions
    ↓
Evaluate Form
    ↓
Provide Real-Time Voice Feedback
    ↓
Store Workout History
```

## 📸 Example Workflow

### 1. Select Workout

The user logs into the application and selects an exercise or creates a workout routine.

### 2. Start Camera

The camera captures the user's movements in real time.

### 3. Pose Detection

The AI system detects important body landmarks such as:

```text
Shoulders
Elbows
Wrists
Hips
Knees
Ankles
```

### 4. Movement Analysis

The system analyzes changes in body positions and joint angles to determine the current stage of an exercise.

For example, during a squat:

```text
Standing
   ↓
Knees bend
   ↓
Squat position
   ↓
Return upward
   ↓
Rep completed
```

### 5. AI Feedback

The system provides immediate feedback through voice prompts to help the user maintain proper movement.

## Project Structure

```text
AI-GYM-COACH/
│
├── app.py
├── requirements.txt
├── README.md
│
├── models/
│   └── ...
│
├── exercises/
│   ├── squats.py
│   ├── pushups.py
│   └── legs.py
│
├── utils/
│   ├── pose_detection.py
│   ├── rep_counter.py
│   └── voice_feedback.py
│
├── database/
│   └── ...
│
└── assets/
    └── ...
```

> Update the structure above to match your actual repository files.

## Installation

### 1. Clone the repository

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the application

```bash
streamlit run app.py
```

## Requirements

Example dependencies:

```text
streamlit
opencv-python
mediapipe
numpy
pandas
pyttsx3
```

Use the project's actual `requirements.txt` as the source of truth.

## Use Cases

AI Gym Coach can be used for:

* Home workouts
* Beginner fitness training
* Exercise form assistance
* Rep tracking
* Personalized workout sessions
* Virtual fitness coaching
* Computer vision-based fitness applications

## Future Improvements

* More exercise types
* Advanced posture correction
* Personalized workout recommendations
* Calorie and energy expenditure estimation
* Progress analytics
* AI-generated workout plans
* Multi-person workout tracking
* Improved liveness and movement validation
* Cloud-based workout history
* Mobile application support

## Author

**Rati Kumari Akela**

Computer Science Engineering Student
Interested in **Artificial Intelligence, Machine Learning, Computer Vision and Software Development**
