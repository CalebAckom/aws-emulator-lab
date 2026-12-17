import os
import uuid

import boto3
import pytest
from botocore.exceptions import ClientError


@pytest.fixture
def s3():
    session = boto3.Session()

    return session.client(
        "s3",
        endpoint_url=os.environ["AWS_ENDPOINT_URL"],
        region_name="us-east-1",
        verify=os.environ["AWS_CA_BUNDLE"],
    )


@pytest.fixture
def bucket(s3):
    name = f"pytest-s3-{uuid.uuid4().hex[:12]}"

    s3.create_bucket(Bucket=name)

    yield name

    # Clean up objects before deleting the bucket.
    response = s3.list_objects_v2(Bucket=name)

    for item in response.get("Contents", []):
        s3.delete_object(Bucket=name, Key=item["Key"])

    s3.delete_bucket(Bucket=name)


def test_create_and_list_bucket(s3, bucket):
    response = s3.list_buckets()

    bucket_names = [
        item["Name"] for item in response["Buckets"]
    ]

    assert bucket in bucket_names


def test_upload_and_download_object(s3, bucket):
    key = "hello.txt"
    content = b"Hello from pytest and AWS Emulator!"

    s3.put_object(
        Bucket=bucket,
        Key=key,
        Body=content,
    )

    response = s3.get_object(
        Bucket=bucket,
        Key=key,
    )

    assert response["Body"].read() == content


def test_missing_object_returns_no_such_key(s3, bucket):
    with pytest.raises(ClientError) as error:
        s3.get_object(
            Bucket=bucket,
            Key="does-not-exist.txt",
        )

    assert error.value.response["Error"]["Code"] == "NoSuchKey"
