from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

class TestRootEndpoint:
    """Tests for the root endpoint '/'"""
    
    def test_read_root_returns_200(self):
        """Test that root endpoint returns status code 200"""
        response = client.get("/")
        assert response.status_code == 200
    
    def test_read_root_returns_expected_json(self):
        """Test that root endpoint returns expected JSON format"""
        response = client.get("/")
        json_data = response.json()
        
        # Check that response is a dictionary
        assert isinstance(json_data, dict)
        
        # Check that it contains the expected key
        assert "message" in json_data
        
        # Check the expected value
        assert json_data["message"] == "Welcome to the Local Link Shortener!"
    
    def test_read_root_content_type(self):
        """Test that root endpoint returns correct content type"""
        response = client.get("/")
        assert response.headers["content-type"] == "application/json"


class TestHealthEndpoint:
    """Tests for the health check endpoint '/health'"""
    
    def test_health_check_returns_200(self):
        """Test that health endpoint returns status code 200"""
        response = client.get("/health")
        assert response.status_code == 200
    
    def test_health_check_returns_expected_json(self):
        """Test that health endpoint returns expected JSON format"""
        response = client.get("/health")
        json_data = response.json()
        
        # Check that response is a dictionary
        assert isinstance(json_data, dict)
        
        # Check that it contains the expected key
        assert "status" in json_data
        
        # Check the expected value
        assert json_data["status"] == "ok"
    
    def test_health_check_content_type(self):
        """Test that health endpoint returns correct content type"""
        response = client.get("/health")
        assert response.headers["content-type"] == "application/json"


class TestNonExistentEndpoints:
    """Tests for non-existent endpoints to ensure proper 404 handling"""
    
    def test_non_existent_endpoint_returns_404(self):
        """Test that non-existent endpoint returns 404"""
        response = client.get("/non-existent")
        assert response.status_code == 404
    
    def test_non_existent_endpoint_json_format(self):
        """Test that 404 response has proper JSON format"""
        response = client.get("/non-existent")
        json_data = response.json()
        
        # FastAPI returns a standard 404 format
        assert isinstance(json_data, dict)
        assert "detail" in json_data
        assert json_data["detail"] == "Not Found"


# Example of how to test with different HTTP methods
class TestHTTPMethods:
    """Tests for HTTP method handling"""
    
    def test_root_only_accepts_get(self):
        """Test that root endpoint only accepts GET requests"""
        # GET should work
        response = client.get("/")
        assert response.status_code == 200
        
        # POST should return 405 Method Not Allowed
        response = client.post("/")
        assert response.status_code == 405
        
        # PUT should return 405 Method Not Allowed
        response = client.put("/")
        assert response.status_code == 405
        
        # DELETE should return 405 Method Not Allowed
        response = client.delete("/")
        assert response.status_code == 405
    
    def test_health_only_accepts_get(self):
        """Test that health endpoint only accepts GET requests"""
        # GET should work
        response = client.get("/health")
        assert response.status_code == 200
        
        # POST should return 405 Method Not Allowed
        response = client.post("/health")
        assert response.status_code == 405
