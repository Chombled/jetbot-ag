"""
Run the trained YOLO model on camera frames and publish the best target box.

Subscribes to the JetBot camera (raw or JPEG-compressed) and publishes one
sensor_msgs/RegionOfInterest per frame on ``bbox``, the topic bbox_follower
listens to. Frames without a target produce an empty ROI, which the tracker
treats as target loss. Box coordinates are scaled to a frame ``image_width``
pixels wide, so detector and follower must share that parameter.

Needs the ``ultralytics`` Python package. ``weights`` accepts anything
ultralytics can load: best.pt, an ONNX export, or a TensorRT .engine.
"""

from time import monotonic

import cv2
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CompressedImage, Image, RegionOfInterest

from jetbot_vision.detection import best_box, scale_box


class YoloDetector(Node):
    """Publish one target box for every camera frame."""

    def __init__(self):
        super().__init__('yolo_detector')
        weights = self.declare_parameter('weights', '').value
        image_topic = self.declare_parameter('image_topic', '/camera/image_raw').value
        compressed = self.declare_parameter('compressed', True).value
        target_class = self.declare_parameter('target_class', 'jetbot').value
        self.confidence = self.declare_parameter('confidence', 0.5).value
        self.imgsz = self.declare_parameter('imgsz', 640).value
        self.device = self.declare_parameter('device', '').value or None
        self.image_width = self.declare_parameter('image_width', 224).value
        if not weights:
            raise ValueError('set the weights parameter to the trained model, '
                             'e.g. -p weights:=/path/to/best.pt')
        if self.image_width < 1 or not 0 < self.confidence < 1:
            raise ValueError('image_width must be positive and confidence in (0, 1)')

        from ultralytics import YOLO  # heavy import, only after parameters check out
        self.model = YOLO(weights, task='detect')
        names = self.model.names
        if target_class:
            self.classes = [i for i, name in names.items() if name == target_class]
            if not self.classes:
                raise ValueError('class {!r} not in model, which knows {}'.format(
                    target_class, sorted(names.values())))
        else:
            self.classes = None  # follow any class

        self.publisher = self.create_publisher(RegionOfInterest, 'bbox', 1)
        self.preview = self.create_publisher(Image, 'bbox_preview', 1)
        if compressed:
            self.create_subscription(CompressedImage, image_topic.rstrip('/') + '/compressed',
                                     self.on_compressed, qos_profile_sensor_data)
        else:
            self.create_subscription(Image, image_topic, self.on_raw,
                                     qos_profile_sensor_data)
        self.frames = 0
        self.hits = 0
        self.stats_since = monotonic()
        self.get_logger().info('Loaded {} (target: {}), listening on {}{}'.format(
            weights, target_class or 'any class', image_topic,
            '/compressed' if compressed else ''))

    def on_compressed(self, msg):
        """Decode a JPEG frame."""
        frame = cv2.imdecode(np.frombuffer(msg.data, np.uint8), cv2.IMREAD_COLOR)
        if frame is None:
            self.get_logger().warning('could not decode compressed frame',
                                      throttle_duration_sec=5.0)
            return
        self.detect(frame, msg.header)

    def on_raw(self, msg):
        """Wrap a bgr8 or rgb8 frame without copying it."""
        if msg.encoding not in ('bgr8', 'rgb8'):
            self.get_logger().warning('unsupported encoding {}'.format(msg.encoding),
                                      throttle_duration_sec=5.0)
            return
        rows = np.frombuffer(msg.data, np.uint8).reshape(msg.height, msg.step)
        frame = rows[:, :msg.width * 3].reshape(msg.height, msg.width, 3)
        if msg.encoding == 'rgb8':
            frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        self.detect(frame, msg.header)

    def detect(self, frame, header):
        """Run the model and publish the most confident target, if any."""
        height, width = frame.shape[:2]
        result = self.model.predict(frame, imgsz=self.imgsz, conf=self.confidence,
                                    classes=self.classes, device=self.device,
                                    verbose=False)[0]
        boxes = result.boxes
        corners = best_box(boxes.xyxy.cpu().numpy(), boxes.conf.cpu().numpy())
        roi = RegionOfInterest()
        if corners is not None:
            scaled = scale_box(corners, width, height, self.image_width)
            if scaled is not None:
                roi.x_offset, roi.y_offset, roi.width, roi.height = scaled
                self.hits += 1
        self.publisher.publish(roi)
        if self.preview.get_subscription_count():
            self.publish_preview(frame, roi, header)
        self.log_stats()

    def publish_preview(self, frame, roi, header):
        """Draw the published ROI and the centerline on the scaled frame."""
        height = max(1, round(frame.shape[0] * self.image_width / frame.shape[1]))
        image = cv2.resize(frame, (self.image_width, height))
        cv2.line(image, (self.image_width // 2, 0), (self.image_width // 2, height),
                 (80, 80, 80), 1)
        if roi.width and roi.height:
            cv2.rectangle(image, (roi.x_offset, roi.y_offset),
                          (roi.x_offset + roi.width - 1, roi.y_offset + roi.height - 1),
                          (0, 255, 0), 2)
        msg = Image()
        msg.header = header
        msg.height, msg.width = image.shape[:2]
        msg.encoding = 'bgr8'
        msg.step = msg.width * 3
        msg.data = image.tobytes()
        self.preview.publish(msg)

    def log_stats(self):
        """Report frame rate and hit rate every ten seconds."""
        self.frames += 1
        elapsed = monotonic() - self.stats_since
        if elapsed < 10.0:
            return
        self.get_logger().info('{:.1f} frames/s, target seen in {:.0%}'.format(
            self.frames / elapsed, self.hits / self.frames))
        self.frames = self.hits = 0
        self.stats_since = monotonic()


def main(args=None):
    """Run the detector until ROS shuts down."""
    rclpy.init(args=args)
    node = YoloDetector()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
