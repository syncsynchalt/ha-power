import time
import utime
from picographics import PicoGraphics, DISPLAY_PICO_DISPLAY, PEN_RGB332
from pimoroni import RGBLED
from picovector import PicoVector
import network
import requests

import secrets

wlan = network.WLAN(network.STA_IF)

display = PicoGraphics(display=DISPLAY_PICO_DISPLAY, pen_type=PEN_RGB332, rotate=180)
display.set_backlight(0.7)
WIDTH, HEIGHT = display.get_bounds()

# vector = PicoVector(display)
# vector.set_font("/font.af", int(HEIGHT * 0.8))

led = RGBLED(6, 7, 8)  ## pin numbers

# set up constants for drawing
BLACK = display.create_pen(  0,   0,   0)
WHITE = display.create_pen(255, 255, 255)
RED   = display.create_pen(255,   0,   0)
GREEN = display.create_pen(  0, 255,   0)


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
        print("waiting, status %s..." % wlan.status())
        utime.sleep(1)
    ip = wlan.ifconfig()[0]
            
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

    display.set_font('bitmap8')
    display.set_pen(BLACK)
    display.clear()
    display.set_pen(pen)

    s = "%dW" % consumption
    for scale in reversed(range(1, 12)):
        w = display.measure_text(s, scale)
        h = 7*scale
        if w > WIDTH-24:
            continue
        top = int(HEIGHT/2 - h/2)
        left = int(WIDTH/2 - w/2)
        display.text(s, left, top, WIDTH, scale)
    
        # x, y, w, h = vector.measure_text(s, 0, 0, None)
        # print(x, y, w, h)
        # vector.text(s, int(WIDTH/2 - w/2), int(HEIGHT/2+h/2), None)
        break
    display.update()


if __name__=='__main__':
    led.set_rgb(2, 2, 0)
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
