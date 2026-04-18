import pytest
from httpx import AsyncClient
from tests.conftest import create_test_user, login_test_user

# Mark all tests in this file to run asynchronously
# Since conftest.py specifies anyio, we use the anyio mark to run async tests
pytestmark = pytest.mark.anyio

async def test_users_table_empty(client: AsyncClient):
    """
    Test that initially, the users table is completely empty.
    The `client` parameter automatically injects the AsyncClient fixture from conftest.py.
    """
    # Use the test client to make a GET request to the /users endpoint
    response = await client.get("/api/account/users")
    
    # Assert that the status code is 200 OK. 
    # This means our server successfully processed the request without errors.
    assert response.status_code == 200
    
    # Since the database is empty at the start of this test, the resulting JSON should be an empty list.
    assert response.json() == []


async def test_register_superuser(client: AsyncClient):
    """
    Test the superuser registration functionality.
    """
    # 1. Prepare the JSON payload containing the new user's data
    user_data = {
        "fullname": "Test Super User",
        "email": "superuser@example.com",
        "password": "strongpassword"
    }
    
    # 2. Send a POST request to the registration endpoint with the user data
    response = await client.post("/api/account/register-superuser", json=user_data)
    
    # 3. Assert that the HTTP Status Code is 201 Created.
    # It is a standard practice to return 201 when a new resource is successfully created.
    assert response.status_code == 201
    
    # 4. Extract the JSON body from the response
    data = response.json()
    
    # 5. Verify the returned data matches what we expect
    # This ensures our FastAPI endpoint is returning the UserOut schema properly!
    assert data["email"] == "superuser@example.com"
    assert data["fullname"] == "Test Super User"
    assert "id" in data
    # IMPORTANT: We should NOT be returning the user's password in the response!
    assert "password" not in data


async def test_login_user(client: AsyncClient):
    """
    Test logging in a user and receiving access/refresh cookies.
    """
    # 1. First, create a user in our test database. 
    # We use a helper function from conftest.py to avoid repeating registration logic.
    await create_test_user(client, email="loginuser@example.com", password="loginpass")
    
    # 2. Try logging in with the correct credentials
    login_data = {
        "email": "loginuser@example.com",
        "password": "loginpass"
    }
    
    response = await client.post("/api/account/login", json=login_data)
    
    # 3. Assert login is completely successful (Status 200 OK)
    assert response.status_code == 200
    assert response.json()["message"] == "Login successful"
    
    # 4. Fastapi sets `httponly` cookies for our tokens. Let's make sure they exist!
    # Validating cookies are sent successfully
    assert "access_token" in response.cookies
    assert "refresh_token" in response.cookies


async def test_get_current_me_requires_auth(client: AsyncClient):
    """
    Test that the /me endpoint properly blocks unauthenticated requests.
    """
    # 1. In this test, we DO NOT log in beforehand.
    # The client contains no access code/cookies.
    response = await client.get("/api/account/me")
    
    # 2. We EXPECT the server to reject the request with HTTP 401 Unauthorized.
    # Asserting for failures is just as important as asserting for successes!
    assert response.status_code == 401


async def test_get_current_me_authenticated(client: AsyncClient):
    """
    Test that an authenticated user can access their own profile data.
    """
    # 1. Create a brand new user
    await create_test_user(
        client, 
        email="me@example.com", 
        password="mepassword", 
        fullname="Me User"
    )
    
    # 2. Log them in!
    # Here, we use our login helper. 
    # It uses `client.post` which will automatically save cookies for this specific test client.
    await login_test_user(client, email="me@example.com", password="mepassword")
    
    # 3. Request the protected profile endpoint.
    # Since the client automatically passes cookies stored from the login step, this should pass!
    response = await client.get("/api/account/me")
    
    # 4. Make sure it's successful! And confirm the returned data is correct.
    assert response.status_code == 200
    
    data = response.json()
    assert data["email"] == "me@example.com"
    assert data["fullname"] == "Me User"
