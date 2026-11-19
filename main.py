import time
import utime
from picographics import PicoGraphics, DISPLAY_PICO_DISPLAY, PEN_RGB565
from pimoroni import RGBLED
from picovector import PicoVector
import network
import requests

import secrets

wlan = network.WLAN(network.STA_IF)

display = PicoGraphics(display=DISPLAY_PICO_DISPLAY, pen_type=PEN_RGB565, rotate=0)
display.set_backlight(0.8)

vector = PicoVector(display)
vector.set_font("/font.af", 10)

led = RGBLED(6, 7, 8)  ## pin numbers

# set up constants for drawing
WIDTH, HEIGHT = display.get_bounds()
BLACK = display.create_pen(0, 0, 0)
WHITE = display.create_pen(255, 255, 255)
RED = display.create_pen(255, 0, 0)
GREEN = display.create_pen(0, 255, 0)



def display_line(s: str):
    print("displaying line: %s" % s)
    display.set_font('bitmap8')
    display.set_pen(BLACK)
    display.clear()
    display.set_pen(WHITE)
    display.text(s, 2, 2, WIDTH-2, 4)
    display.update()
    utime.sleep(1)


def get_sensor_state(sensor: str) -> str:
    tok = secrets.auth_tok
    req = requests.get('http://homeassistant.local/api/states/%s' % sensor,
                        headers = {
                            'Content-Type': 'application/json',
                            'Authorization': 'Bearer %s' % tok
                        })
    data = req.json()
    return data['state']


def connect() -> str:
    ssid = secrets.wifi_ssid
    password = secrets.wifi_pass
    if wlan.isconnected():
        return wlan.ifconfig()[0]

    display_line("Wifi...")
    wlan.active(True)
    wlan.connect(ssid, password)
    while not wlan.isconnected():
        utime.sleep(1)
    try:            
        ip = wlan.ifconfig()[0]
    except Exception as e:
        display_line('Err: %s' % str(e))
        return None
            
    display_line(ip)
    return ip


def display_consumption():
    consumption = int(float(get_sensor_state('sensor.electric_meter_power')))
    print("got consumption: %dW" % consumption)

    if consumption <= 0:
        led.set_rgb(0, min(1, int(consumption/-100)), 0) 
        pen = GREEN
    else:
        led.set_rgb(min(1, int(consumption/100)), 0, 0)
        pen = RED

    display.set_pen(BLACK)
    display.clear()
    display.set_pen(pen)

    s = "%dW" % consumption
    scale = 8
    w = display.measure_text(s, scale)
    display.text(s, int(WIDTH/2 - w/2), 42, WIDTH - 1, scale)
    
    # x, y, w, h = vector.measure_text("%dW" % consumption, 1, 1, None)
    # print("xxx %s %s %s %s" % (x, y, w, h))
    # vector.text("%dW" % consumption, 1, 1, None)
    
    display.update()


if __name__=='__main__':
    led.set_rgb(0, 2, 0)
    connect()
    led.set_rgb(2, 2, 2)

    while True:
        try:
            connect()
            display_consumption()
        except Exception as e:
            display_line('Err: %s' % str(e))
            print(str(e), e)

        time.sleep(5.0)
