import cv2

# Configuration
action_segment_length = 8  # seconds
no_action_segment_length = 1  # seconds
fps = 30

# Load video files
action_cap = cv2.VideoCapture('./rawVideos/8sAction.mp4')
no_action_cap = cv2.VideoCapture('./rawVideos/1sNoAction.mp4')

# Extract action frames (8-second video)
action_frames = []
while True:
    ret, frame = action_cap.read()
    if not ret:
        break
    action_frames.append(frame)
action_cap.release()

# Extract no-action frames (1-second video)
no_action_frames = []
while True:
    ret, frame = no_action_cap.read()
    if not ret:
        break
    no_action_frames.append(frame)
no_action_cap.release()

# Get video dimensions
height, width, layers = action_frames[0].shape if len(action_frames) > 0 else no_action_frames[0].shape

def create_composite_video(output_filename, segments):
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    video_writer = cv2.VideoWriter(output_filename, fourcc, fps, (width, height))
    
    for segment_type, duration in segments:
        if segment_type == 'no_action':
            for _ in range(duration):  # Repeat 1s segment 'duration' times
                for frame in no_action_frames:
                    video_writer.write(frame)
        elif segment_type == 'action':
            for frame in action_frames:  # Use 8s action segment
                    video_writer.write(frame)
    
    video_writer.release()

# customize your video structure to generate a video
video1_segments = [
    ('no_action', 300),  # 5 minutes
    ('action', 1), ('no_action', 34),
    ('action', 1), ('no_action', 34),
    ('action', 1), ('no_action', 34),
    ('action', 1), ('no_action', 10)
]

video2_segments = [
    ('no_action', 300),  # 5 minutes
    ('action', 1), ('no_action', 100),
    ('action', 1), ('no_action', 100),
    ('action', 1), ('no_action', 100),
    ('action', 1), ('no_action', 10)
]

video3_segments = [
    ('no_action', 300),  # 5 minutes
    ('action', 1), ('no_action', 300),
    ('action', 1), ('no_action', 300),
    ('action', 1), ('no_action', 300),
    ('action', 1), ('no_action', 10)
]

video4_segments = [
    ('no_action', 300),  # 5 minutes
    ('action', 1), ('no_action', 76),
    ('action', 1), ('no_action', 76),
    ('action', 1), ('no_action', 76),
    ('action', 1), ('no_action', 10)
]

video5_segments = [
    ('no_action', 300),  # 5 minutes
    ('action', 1), ('no_action', 118),
    ('action', 1), ('no_action', 118),
    ('action', 1), ('no_action', 118),
    ('action', 1), ('no_action', 10)
]

video6_segments = [
    ('no_action', 300),  # 5 minutes
    ('action', 1), ('no_action', 244),
    ('action', 1), ('no_action', 244),
    ('action', 1), ('no_action', 244),
    ('action', 1), ('no_action', 10)
]

# Generate the videos
# create_composite_video("Video1_34s.mp4", video1_segments)
# create_composite_video("Video2_100s.mp4", video2_segments)
# create_composite_video("Video3_300s.mp4", video3_segments)
create_composite_video("Video_244s.mp4", video6_segments)

print("Videos created successfully!")