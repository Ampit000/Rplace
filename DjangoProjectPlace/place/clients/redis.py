import os
import redis
from dotenv import load_dotenv

load_dotenv()
REDIS_PASSWORD=os.getenv("REDIS_PASSWORD")
REDIS_HOST=os.getenv("REDIS_HOST")
REDIS_PORT=int(os.getenv("REDIS_PORT"))
REDIS_DB=int(os.getenv("REDIS_DB"))



class RedisClient():
    def __init__(self):
        self.host = REDIS_HOST
        self.port = REDIS_PORT
        self.db = REDIS_DB
        self.password = REDIS_PASSWORD

        self.client = redis.Redis(
            self.host,
            self.port,
            self.db,
            self.password
        )

    def execute_command(self, *args, **kwargs):
        return self.client.execute_command(*args, **kwargs)

    def set_pixel(self, canvas_key: str, index: int, color_id: int):
        return self.client.execute_command(
            "BITFIELD",
            canvas_key,
            "SET",
            "u5",
            f"#{index}",
            color_id
        )

    def get_canvas(self, canvas_key: str = "canvas"):
        return self.client.get(canvas_key)
