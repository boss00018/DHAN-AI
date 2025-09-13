goals_db = []

def set_goal(data):
    goals_db.append(data)
    return {"status": "Goal set", "goal": data}

def get_goals():
    return {"goals": goals_db}

def track_goal_progress(data):
    # Placeholder for goal progress tracking
    return {"progress": "On track", "goal": data}
