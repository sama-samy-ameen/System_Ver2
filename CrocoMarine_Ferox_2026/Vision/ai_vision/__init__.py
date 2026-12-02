"""ai_vision - a Decoder-centered, latency-aware vision and autonomous control system.

The Decoder (a Strands Decider typed-decision model, or a mock) is the central
decision maker. Perception tools (OpenCV red-box detection, optional SAM/SAM2,
optional OAK-D/depth, optional VLM) are evidence providers the Decoder may call.

This package is deliberately importable with only the Python standard library.
All heavyweight/optional dependencies (cv2, numpy, depthai, torch, transformers,
strands_decider, rclpy) are imported lazily inside the functions that need them,
so that unit tests and the mock scenario run offline.

Nothing here commands real thrusters. The default configuration is mock-only and
movement is disabled in the safety supervisor until explicitly enabled.
"""

__all__ = ["__version__"]

__version__ = "0.1.0"
