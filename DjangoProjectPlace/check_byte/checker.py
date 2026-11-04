import io
import os
import time
from PIL import Image
import requests
from .redis import RedisClient
from dotenv import load_dotenv
import numpy as np
from check_byte.minio import MinioClient
from .unpack import Unpacker

load_dotenv()
CENTRIFUGO_API_URL= os.getenv("CENTRIFUGO_API_URL")
CENTRIFUGO_API_KEY= os.getenv("CENTRIFUGO_API_KEY")
MINIO_PUBLIC_URL = os.getenv("MINIO_PUBLIC_URL")
WIDTH = int(os.getenv("WIDTH", 1000))
HEIGHT = int(os.getenv("HEIGHT", 1000))
PIXELS = WIDTH * HEIGHT


PALETTE = np.array([
    [255, 255, 255, 255], [212, 215, 217, 255], [137, 141, 144, 255], [0,   0,   0,   255],
    [255, 180, 112, 255], [255, 153, 170, 255], [255, 56,  129, 255], [222, 16,  127, 255],
    [228, 171, 255, 255], [180, 74,  192, 255], [129, 30,  159, 255], [81,  82,  82,  255],
    [148, 179, 255, 255], [106, 92,  255, 255], [73,  58,  193, 255], [36,  80,  164, 255],
    [54,  144, 234, 255], [0,   158, 170, 255], [0,   117, 111, 255], [0,   163, 104, 255],
    [0,   204, 120, 255], [126, 237, 86,  255], [160, 255, 74,  255], [255, 248, 184, 255],
    [255, 214, 53,  255], [255, 168, 0,   255], [255, 69,  0,   255], [190, 0,   57,  255],
    [109, 0,   26,  255], [156, 105, 38,  255], [109, 72,  47,  255], [81,  233, 244, 255],
], dtype=np.uint8)


ch = Unpacker(pixels=PIXELS)
m = MinioClient()
r = RedisClient()
def image_producer():
    previous_raw = None
    previous_pixels = None
    last_timestamp = int(time.time() * 1000)
    while True:
        start_time = time.perf_counter()

        correct_canvas = r.get_canvas()

        if correct_canvas is None:
            time.sleep(0.1)
            continue

        # Если холст не менялся — пропускаем
        if previous_raw is not None and correct_canvas == previous_raw:
            time.sleep(0.1)
            continue

        list_color = ch.unpack_new_bytes(correct_canvas)

        if previous_pixels is None:
            rgba_canvas = PALETTE[list_color].reshape((HEIGHT, WIDTH, 4))
            img = Image.fromarray(rgba_canvas, mode="RGBA")
            buffer = io.BytesIO()
            img.save(buffer, format="PNG", compress_level=1)
            full_frame_bytes = buffer.getvalue()
            m.put_image(image_name="full_frame_latest.png",diff_img=full_frame_bytes)
        else:
            diff_mask = (list_color != previous_pixels)

            if np.any(diff_mask):
                diff_rgba = np.zeros((PIXELS, 4), dtype=np.uint8)
                diff_rgba[diff_mask] = PALETTE[list_color[diff_mask]]

                diff_canvas = diff_rgba.reshape((HEIGHT, WIDTH, 4))
                diff_img = Image.fromarray(diff_canvas, mode="RGBA")

                buffer = io.BytesIO()
                diff_img.save(buffer, format="PNG", compress_level=1)
                diff_bytes = buffer.getvalue()
                current_timestamp = int(time.time() * 1000)
                object_name = f"diff_{current_timestamp}_{last_timestamp}.png"
                url = m.put_image(image_name=object_name,diff_img=diff_bytes)
                payload = {
                    "method": "publish",
                    "params": {
                        "channel": "canvas:updates",
                        "data": {
                            "type": "diff",
                            "url": f"{MINIO_PUBLIC_URL}{url}",
                            "timestamp": current_timestamp,
                            "previous_timestamp": last_timestamp
                        }
                    }
                }
                try:
                    requests.post(
                        CENTRIFUGO_API_URL,
                        headers={"Authorization": f"apikey {CENTRIFUGO_API_KEY}", "Content-Type": "application/json"},
                        json=payload
                    )
                except Exception as e:
                    print(str(e))
                last_timestamp = current_timestamp
                full_rgba = PALETTE[list_color].reshape((HEIGHT, WIDTH, 4))
                full_img = Image.fromarray(full_rgba, mode="RGBA")
                with io.BytesIO() as full_buf:
                    full_img.save(full_buf, format="PNG", compress_level=1)
                    m.put_image(image_name="full_frame_latest.png", diff_img=full_buf.getvalue())
        previous_raw = correct_canvas
        previous_pixels = list_color

        elapsed = time.perf_counter() - start_time
        sleep_time = max(0, 0.1 - elapsed)
        time.sleep(sleep_time)

if __name__ == "__main__":
    image_producer()