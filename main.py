# HW2-1-client.py
# Smart Store Access System - Client Side
# Runs on ESP32-S3 with MicroPython

import time
import _thread
import network
from machine import Pin
import socket
import microcoapy

# WiFi Configuration
WIFI_SSID = "Jawad iPhone"
WIFI_PASSWORD = "J22722272"

# Server configuration
SERVER_IP = "172.20.10.10"  # Change to your server's IP address
SERVER_PORT = 5683  # Default CoAP port

# Configure pins
led = Pin(2, Pin.OUT)  # Built-in LED for indication
entry_button = Pin(15, Pin.IN, Pin.PULL_UP)  # Entry door trip sensor
exit_button = Pin(16, Pin.IN, Pin.PULL_UP)  # Exit door trip sensor

# Lock for thread synchronization
lock = _thread.allocate_lock()

# Global variables for button state tracking
last_entry_state = True  # Pull-up resistor means button is HIGH when not pressed
last_exit_state = True
debounce_time = 0.1  # seconds

def connect_wifi(ssid, password):
    """Connect to WiFi network"""
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    
    if not wlan.isconnected():
        print(f"Connecting to WiFi network: {ssid}")
        wlan.connect(ssid, password)
        
        # Wait for connection with timeout
        max_wait = 10
        while max_wait > 0:
            if wlan.isconnected():
                break
            max_wait -= 1
            print("Waiting for connection...")
            time.sleep(1)
            
    if wlan.isconnected():
        print("WiFi connected")
        print(f"Network config: {wlan.ifconfig()}")
        return True
    else:
        print("WiFi connection failed")
        return False

def create_coap_client():
    """Create and initialize a CoAP client"""
    client = microcoapy.Coap()
    client.start()
    return client

def turn_led_green():
    """Turn LED on to simulate green light (door open)"""
    led.value(1)
    
def turn_led_red():
    """Turn LED off to simulate red light (door closed)"""
    led.value(0)

def entry_thread():
    """Thread handling the entry door sensor and communication"""
    global last_entry_state
    client = create_coap_client()
    
    while True:
        current_state = entry_button.value()
        
        # Button pressed (LOW when pressed with pull-up)
        if current_state == 0 and last_entry_state == 1:
            print("Entry button pressed - requesting entry")
            
            # Create request to check if entry is allowed
            messageId = client.get(SERVER_IP, SERVER_PORT, "entry")
            
            # Wait for response with timeout
            response = None
            timeout = time.time() + 3  # 3-second timeout
            
            while time.time() < timeout and response is None:
                response = client.poll(1000)  # Poll for 1 second
                
            if response:
                # Check response payload
                if response.payload and response.payload.decode() == "allowed":
                    print("Entry allowed")
                    with lock:
                        turn_led_green()
                        time.sleep(5)  # Door stays open for 5 seconds
                        turn_led_red()
                else:
                    print("Entry denied - store is at capacity")
                    # Blink LED to indicate denial
                    for _ in range(3):
                        with lock:
                            turn_led_green()
                            time.sleep(0.2)
                            turn_led_red()
                            time.sleep(0.2)
            else:
                print("No response from server")
                
            # Debounce
            time.sleep(debounce_time)
            
        last_entry_state = current_state
        time.sleep(0.1)  # Short delay to prevent CPU hogging

def exit_thread():
    """Thread handling the exit door sensor and communication"""
    global last_exit_state
    client = create_coap_client()
    
    while True:
        current_state = exit_button.value()
        
        # Button pressed (LOW when pressed with pull-up)
        if current_state == 0 and last_exit_state == 1:
            print("Exit button pressed - opening door and notifying server")
            
            # Open the door (in a real system, this might control a different LED)
            with lock:
                turn_led_green()
                
            # Notify server about exit
            messageId = client.put(SERVER_IP, SERVER_PORT, "exit", "customer_exit")
            
            # Wait briefly to ensure the message is sent
            time.sleep(1)
            
            # Keep door open for 5 seconds
            time.sleep(4)  # (1 second already passed above)
            
            with lock:
                turn_led_red()
                
            # Debounce
            time.sleep(debounce_time)
            
        last_exit_state = current_state
        time.sleep(0.1)  # Short delay to prevent CPU hogging

def main():
    """Main function to start the client application"""
    print("Starting Smart Store Access System Client...")
    
    # Connect to WiFi
    wifi_connected = connect_wifi(WIFI_SSID, WIFI_PASSWORD)
    if not wifi_connected:
        print("Cannot proceed without WiFi connection. Exiting...")
        return
    
    # Initialize LED to red (door closed)
    turn_led_red()
    
    try:
        # Start entry and exit threads
        _thread.start_new_thread(entry_thread, ())
        _thread.start_new_thread(exit_thread, ())
        
        # Keep main thread alive
        while True:
            time.sleep(1)
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()