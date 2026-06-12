#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import String
from cv_bridge import CvBridge
import cv2
import mediapipe as mp


def draw_bbox(frame, bbox, color=(0, 255, 0), thickness=2, text=None):
	"""
	Draws a bounding box with an optional text above
	"""
	x1, y1, x2, y2 = bbox

	cv2.rectangle(frame, (x1, y1), (x2, y2), color, thickness)
	if text:
		cv2.putText(frame, text, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 1, color, thickness)


def draw_corner_bbox(frame, bbox, corner_len, color=(0, 255, 0), thickness=3, text=None):
	"""
	Draws bounding box corners with an optional text below
	"""
	x1, y1, x2, y2 = bbox

	# top left
	cv2.line(frame, (x1, y1), (x1 + corner_len, y1), color, thickness)
	cv2.line(frame, (x1, y1), (x1, y1 + corner_len), color, thickness)

	# top right
	cv2.line(frame, (x2, y1), (x2 - corner_len, y1), color, thickness)
	cv2.line(frame, (x2, y1), (x2, y1 + corner_len), color, thickness)

	# bottom left
	cv2.line(frame, (x1, y2), (x1 + corner_len, y2), color, thickness)
	cv2.line(frame, (x1, y2), (x1, y2 - corner_len), color, thickness)

	# bottom right
	cv2.line(frame, (x2, y2), (x2 - corner_len, y2), color, thickness)
	cv2.line(frame, (x2, y2), (x2, y2 - corner_len), color, thickness)

	if text:
		cv2.putText(frame, text, (x1, y2 + 30), cv2.FONT_HERSHEY_SIMPLEX, 1, color, thickness)


def calc_coverage(bbox_prim, bbox_sec):
	"""
	Calculates how much of bbox_sec is in bbox_prim
	"""

	bbox_prim_x1, bbox_prim_y1, bbox_prim_x2, bbox_prim_y2 = bbox_prim
	bbox_sec_x1, bbox_sec_y1, bbox_sec_x2, bbox_sec_y2 = bbox_sec

	# https://math.stackexchange.com/questions/99565/simplest-way-to-calculate-the-intersect-area-of-two-rectangles
	x_overlap = max(0, min(bbox_prim_x2, bbox_sec_x2) - max(bbox_prim_x1, bbox_sec_x1))
	y_overlap = max(0, min(bbox_prim_y2, bbox_sec_y2) - max(bbox_prim_y1, bbox_sec_y1))

	return (x_overlap * y_overlap) / (((bbox_sec_x2 - bbox_sec_x1) * (bbox_sec_y2 - bbox_sec_y1)))


def recognize_gesture(lm):
	"""
	Outputs a string of non-exclusive gestures with ' ' as delimeter
	"""
	thumb_up = lm[4].x > lm[3].x > lm[2].x
	index_up = lm[8].y < lm[7].y < lm[6].y < lm[5].y
	middle_up = lm[12].y < lm[11].y < lm[10].y < lm[9].y
	ring_up = lm[16].y < lm[15].y < lm[14].y < lm[13].y
	pinky_up = lm[20].y < lm[19].y < lm[18].y < lm[17].y
	
	gestures = []

	# whole palm
	if thumb_up and index_up and middle_up and ring_up and pinky_up:
		return 'palm'

	# up/down
	if index_up and (not middle_up) and (not ring_up):
		gestures.append('index')
	if middle_up and index_up and (not ring_up):
		gestures.append('victory')

	# left/right
	if thumb_up and (not pinky_up):
		gestures.append('thumb')
	if pinky_up and (not thumb_up):
		gestures.append('pinky')

	if gestures:
		return ' '.join(gestures)
	return None


class PerceptionNode(Node):
	def __init__(self):
		super().__init__('perception')
		self.bridge = CvBridge()

		self.last_gestures = None
		self.stable_gestures = None
		self.gesture_filter_n = 0
		self.gesture_filter_len = 3

		self.mp_hands = mp.solutions.hands
		self.mp_face = mp.solutions.face_detection
		self.mp_drawing = mp.solutions.drawing_utils

		# https://github.com/google-ai-edge/mediapipe/blob/master/docs/solutions/hands.md
		self.hands = self.mp_hands.Hands(
			static_image_mode=False,		# video stream
			max_num_hands = 1,				# only right hand
			min_detection_confidence = 0.7	# default 0.5
		)

		# https://github.com/google-ai-edge/mediapipe/blob/master/docs/solutions/face_detection.md
		self.face = self.mp_face.FaceDetection(
			model_selection = 0,			# short-range
			min_detection_confidence = 0.7	# default 0.5
		)

		self.sub = self.create_subscription(Image, '/image_raw', self.image_callback, 1)
		self.pub_image = self.create_publisher(Image, '/image_recognized', 1)
		self.pub_gesture = self.create_publisher(String, '/gestures', 1)


	def image_callback(self, msg):
		frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
		frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)	# mediapipe expects RGB
		frame_h, frame_w = frame.shape[:2]

		bbox_face = None
		bbox_detect = None
		bbox_hand = None

		face_score = None

		face_results = self.face.process(frame_rgb)
		hand_results = self.hands.process(frame_rgb)

		DETECTION_H = 200
		DETECTION_W = 200
		DETECTION_OFFSET = 30
		
		# processing face
		if face_results.detections:
			detection = face_results.detections[0]		# sorted by confidence

			bbox = detection.location_data.relative_bounding_box

			# face
			bboxf_x1 = int(bbox.xmin * frame_w)
			bboxf_y1 = int(bbox.ymin * frame_h)
			bboxf_x2 = bboxf_x1 + int(bbox.width * frame_w)
			bboxf_y2 = bboxf_y1 + int(bbox.height * frame_h)

			bbox_face = (bboxf_x1, bboxf_y1, bboxf_x2, bboxf_y2)
			face_score = f'{detection.score[0]:.0%}'

			# detection area
			bboxd_x2 = bboxf_x1 - DETECTION_OFFSET
			bboxd_x1 = bboxd_x2 - DETECTION_W
			bboxd_y1 = bboxf_y1
			bboxd_y2 = bboxd_y1 + DETECTION_H

			bbox_detect = (bboxd_x1, bboxd_y1, bboxd_x2, bboxd_y2)

		# processing hand
		if hand_results.multi_hand_landmarks:
			if hand_results.multi_handedness[0].classification[0].label == 'Left':	# mirrored
				hand_landmarks = hand_results.multi_hand_landmarks[0]

				self.mp_drawing.draw_landmarks(frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS)

				# bounding box from landmarks
				xs = [lm.x for lm in hand_landmarks.landmark]
				ys = [lm.y for lm in hand_landmarks.landmark]

				bboxd_x1 = int(min(xs) * frame_w)
				bboxd_y1 = int(min(ys) * frame_h)
				bboxd_x2 = int(max(xs) * frame_w)
				bboxd_y2 = int(max(ys) * frame_h)

				bbox_hand = (bboxd_x1, bboxd_y1, bboxd_x2, bboxd_y2)

		if bbox_face:
			draw_bbox(frame, bbox_face, text=face_score)
		# debugging
		# if bbox_hand:
		# 	draw_bbox(frame, bbox_hand, color=(0, 0, 255))

		if bbox_detect:
			if bbox_hand and (calc_coverage(bbox_detect, bbox_hand) >= 0.5):
				# gesture filtering
				gestures = recognize_gesture(hand_landmarks.landmark)
				if gestures == self.last_gestures:
					self.gesture_filter_n = min(self.gesture_filter_n + 1, self.gesture_filter_len)
				else:
					self.gesture_filter_n = 0
				self.last_gestures = gestures
				
				if self.gesture_filter_n >= self.gesture_filter_len:
					self.stable_gestures = gestures
				gestures = self.stable_gestures

				# gesture output
				draw_corner_bbox(frame, bbox_detect, 20, color=(0, 255, 0), text=gestures)
				if gestures:
					self.pub_gesture.publish(String(data=gestures))
			else:
				draw_corner_bbox(frame, bbox_detect, 20, color=(0, 0, 255))

		self.pub_image.publish(self.bridge.cv2_to_imgmsg(frame, encoding='bgr8'))


def main(args=None):
	rclpy.init(args=args)
	node = PerceptionNode()
	rclpy.spin(node)
	node.destroy_node()
	rclpy.shutdown()


if __name__ == '__main__':
	main()
