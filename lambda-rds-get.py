
import pymysql
import json
import os

# Database connection details from environment variables
DB_HOST = os.environ['DB_HOST']
DB_USER = os.environ['DB_USER']
DB_PASSWORD = os.environ['DB_PASSWORD']
DB_NAME = os.environ['DB_NAME']


# Connect to RDS MySQL
def connect_to_rds():
    return pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=10
    )


# Lambda handler
def lambda_handler(event, context):
    try:
        method = event.get('httpMethod', '')

        if method == 'GET':
            return get_data()

        elif method == 'POST':
            return post_data(event)

        else:
            return {
                'statusCode': 405,
                'headers': {
                    'Content-Type': 'application/json'
                },
                'body': json.dumps({
                    'error': 'Method Not Allowed'
                })
            }

    except Exception as e:
        print("Lambda Error:", str(e))

        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({
                'error': 'Internal Server Error'
            })
        }


# GET request handler
def get_data():
    connection = None

    try:
        connection = connect_to_rds()

        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM users")
            result = cursor.fetchall()

        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps(result, default=str)
        }

    except Exception as e:
        print("GET Error:", str(e))

        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({
                'error': str(e)
            })
        }

    finally:
        if connection:
            connection.close()


# POST request handler
def post_data(event):
    connection = None

    try:
        body = event.get('body')

        if not body:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json'
                },
                'body': json.dumps({
                    'error': 'Missing request body'
                })
            }

        # Parse JSON request body
        data = json.loads(body)

        username = data.get('username')
        email = data.get('email')

        # Validate required fields
        if not username or not email:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json'
                },
                'body': json.dumps({
                    'error': 'Missing required fields: username or email'
                })
            }

        # Connect to RDS
        connection = connect_to_rds()

        try:
            with connection.cursor() as cursor:

                # Insert user data
                sql = """
                    INSERT INTO users (username, email)
                    VALUES (%s, %s)
                """

                cursor.execute(sql, (username, email))

                # Get inserted record ID
                user_id = cursor.lastrowid

            # Save changes
            connection.commit()

            return {
                'statusCode': 201,
                'headers': {
                    'Content-Type': 'application/json'
                },
                'body': json.dumps({
                    'message': 'User created successfully',
                    'user_id': user_id,
                    'username': username,
                    'email': email
                })
            }

        except Exception:
            connection.rollback()
            raise

    except json.JSONDecodeError:
        return {
            'statusCode': 400,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({
                'error': 'Invalid JSON format'
            })
        }

    except Exception as e:
        print("POST Error:", str(e))

        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({
                'error': str(e)
            })
        }

    finally:
        if connection:
            connection.close()
