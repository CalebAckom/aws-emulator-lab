import os
import uuid

import boto3
import pytest
from botocore.exceptions import ClientError


@pytest.fixture
def sqs():
    return boto3.Session().client(
        "sqs",
        endpoint_url=os.environ["AWS_ENDPOINT_URL"],
        region_name="us-east-1",
        verify=os.environ["AWS_CA_BUNDLE"],
    )


@pytest.fixture
def queue(sqs):
    response = sqs.create_queue(
        QueueName=f"pytest-queue-{uuid.uuid4().hex[:10]}"
    )

    queue_url = response["QueueUrl"]

    yield queue_url

    sqs.delete_queue(QueueUrl=queue_url)


def test_create_and_list_queue(sqs, queue):
    response = sqs.list_queues()

    assert queue in response.get("QueueUrls", [])


def test_send_and_receive_message(sqs, queue):
    message_body = "Hello from pytest and AWS Emulator!"

    sqs.send_message(
        QueueUrl=queue,
        MessageBody=message_body,
    )

    response = sqs.receive_message(
        QueueUrl=queue,
        MaxNumberOfMessages=1,
        WaitTimeSeconds=0,
    )

    messages = response.get("Messages", [])

    assert len(messages) == 1
    assert messages[0]["Body"] == message_body


def test_delete_message(sqs, queue):
    sqs.send_message(
        QueueUrl=queue,
        MessageBody="Message to delete",
    )

    response = sqs.receive_message(
        QueueUrl=queue,
        MaxNumberOfMessages=1,
        WaitTimeSeconds=0,
    )

    message = response["Messages"][0]

    sqs.delete_message(
        QueueUrl=queue,
        ReceiptHandle=message["ReceiptHandle"],
    )

    response = sqs.receive_message(
        QueueUrl=queue,
        MaxNumberOfMessages=1,
        WaitTimeSeconds=0,
    )

    assert "Messages" not in response


def test_nonexistent_queue_returns_error(sqs):
    with pytest.raises(ClientError) as error:
        sqs.receive_message(
            QueueUrl=(
                f"{os.environ['AWS_ENDPOINT_URL']}"
                "/000000000000/nonexistent-queue"
            ),
            MaxNumberOfMessages=1,
        )

    assert error.value.response["Error"]["Code"] in (
        "AWS.SimpleQueueService.NonExistentQueue",
        "AWS.SimpleQueueService.NonExistentQueueException",
    )
