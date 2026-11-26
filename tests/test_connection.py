from utils.driver import create_driver
def test_appium_connection():
    driver = create_driver()
    
    try:
        assert driver.session_id is not None
        
        print("Session ID:", driver.session_id)
        print("Device :", driver.capabilities.get("deviceName"))
        print("Platform:", driver.capabilities.get("platformName"))
    
    finally:
        driver.quit()