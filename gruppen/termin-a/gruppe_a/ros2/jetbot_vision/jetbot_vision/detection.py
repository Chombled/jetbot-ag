"""Turn raw detector output into the single pixel box the tracker expects."""


def best_box(boxes, scores):
    """Return the (x1, y1, x2, y2) box with the highest score, or None."""
    if len(scores) == 0:
        return None
    best = max(range(len(scores)), key=lambda i: scores[i])
    return tuple(float(v) for v in boxes[best])


def scale_box(box, frame_width, frame_height, out_width):
    """
    Map a corner box from the camera frame into a frame out_width pixels wide.

    Both axes use the same factor, so the output frame keeps the camera's
    aspect ratio. The result is (x, y, width, height) in whole pixels, clipped
    so that x + width never exceeds out_width (the tracker rejects such boxes).
    Returns None when nothing of the box is left after clipping.
    """
    scale = out_width / frame_width
    out_height = max(1, round(frame_height * scale))
    x1, y1, x2, y2 = box
    left = min(max(round(x1 * scale), 0), out_width)
    right = min(max(round(x2 * scale), 0), out_width)
    top = min(max(round(y1 * scale), 0), out_height)
    bottom = min(max(round(y2 * scale), 0), out_height)
    if right <= left or bottom <= top:
        return None
    return left, top, right - left, bottom - top
