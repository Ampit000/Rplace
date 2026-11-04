import io
import os
from dotenv import load_dotenv
from minio import Minio
load_dotenv()
MINIO_ROOT_USER=os.getenv("MINIO_ROOT_USER")
MINIO_ROOT_PASSWORD=os.getenv("MINIO_ROOT_PASSWORD")
BUCKET_NAME=os.getenv("BUCKET_NAME")

class MinioClient(object):
    def __init__(self):
        self.endpoint = "minio:9000"
        self.access_key = MINIO_ROOT_USER
        self.secret_key = MINIO_ROOT_PASSWORD
        self.secure = False
        self.bucket_name = BUCKET_NAME

        self.minio_client = Minio(
            endpoint= self.endpoint,
            access_key=self.access_key,
            secret_key=self.secret_key,
            secure= self.secure
        )
        self.check_bucket()
    def check_bucket(self):
        if not self.minio_client.bucket_exists(self.bucket_name):
            self.minio_client.make_bucket(self.bucket_name)

    def put_image(self,image_name,diff_img):
        stream = io.BytesIO(diff_img)
        self.minio_client.put_object(
            bucket_name=self.bucket_name,
            object_name=image_name,
            data=stream,
            length=len(diff_img),
            content_type="image/png"
        )
        return f"/{self.bucket_name}/{image_name}"