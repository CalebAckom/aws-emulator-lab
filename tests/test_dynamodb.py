import os
import uuid

import boto3
import pytest
from botocore.exceptions import ClientError


@pytest.fixture
def dynamodb():
    return boto3.Session().client(
        "dynamodb",
        endpoint_url=os.environ["AWS_ENDPOINT_URL"],
        region_name="us-east-1",
        verify=os.environ["AWS_CA_BUNDLE"],
    )


@pytest.fixture
def table(dynamodb):
    table_name = f"pytest-users-{uuid.uuid4().hex[:10]}"

    dynamodb.create_table(
        TableName=table_name,
        AttributeDefinitions=[
            {"AttributeName": "userId", "AttributeType": "S"}
        ],
        KeySchema=[
            {"AttributeName": "userId", "KeyType": "HASH"}
        ],
        BillingMode="PAY_PER_REQUEST",
    )

    waiter = dynamodb.get_waiter("table_exists")
    waiter.wait(TableName=table_name)

    yield table_name

    dynamodb.delete_table(TableName=table_name)


def test_create_and_describe_table(dynamodb, table):
    response = dynamodb.describe_table(TableName=table)

    assert response["Table"]["TableName"] == table
    assert response["Table"]["TableStatus"] == "ACTIVE"


def test_put_and_get_item(dynamodb, table):
    item = {
        "userId": {"S": "user-001"},
        "name": {"S": "Caleb"},
        "role": {"S": "DevOps Engineer"},
    }

    dynamodb.put_item(
        TableName=table,
        Item=item,
    )

    response = dynamodb.get_item(
        TableName=table,
        Key={"userId": {"S": "user-001"}},
    )

    assert response["Item"] == item


def test_update_item(dynamodb, table):
    dynamodb.put_item(
        TableName=table,
        Item={
            "userId": {"S": "user-002"},
            "role": {"S": "DevOps Engineer"},
        },
    )

    response = dynamodb.update_item(
        TableName=table,
        Key={"userId": {"S": "user-002"}},
        UpdateExpression="SET #r = :role",
        ExpressionAttributeNames={"#r": "role"},
        ExpressionAttributeValues={
            ":role": {"S": "Cloud Engineer"}
        },
        ReturnValues="ALL_NEW",
    )

    assert response["Attributes"]["role"]["S"] == "Cloud Engineer"


def test_delete_item(dynamodb, table):
    key = {"userId": {"S": "user-003"}}

    dynamodb.put_item(
        TableName=table,
        Item={
            "userId": {"S": "user-003"},
            "name": {"S": "Test User"},
        },
    )

    dynamodb.delete_item(
        TableName=table,
        Key=key,
    )

    response = dynamodb.get_item(
        TableName=table,
        Key=key,
    )

    assert "Item" not in response


def test_nonexistent_table_returns_resource_not_found(dynamodb):
    with pytest.raises(ClientError) as error:
        dynamodb.describe_table(
            TableName=f"missing-{uuid.uuid4().hex[:10]}"
        )

    assert (
        error.value.response["Error"]["Code"]
        == "ResourceNotFoundException"
    )
