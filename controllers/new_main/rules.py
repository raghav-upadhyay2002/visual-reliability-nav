"""Constants that define a run: when it counts as success or collision, and how start positions are placed."""

TARGET_RADIUS = 0.1             # m, success: robot centre this close to the ball
COLLISION_CLEARANCE_M = 0.04    # m, collision: robot centre this close to a wall surface (e-puck radius ~0.037 m)

EPUCK_RESTING_Z = 0.0248092     # m, height of a robot / ball standing on the floor (used when teleporting them)
BALL_RESTING_Z = 0.030379
SPAWN_MIN_SEPARATION_FRACTION = 0.5     # random starts: robot and ball at least this share of the grid size apart (in cells)
