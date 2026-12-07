import time
import utime
import machine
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


def wifi_status(s: int) -> str:
    ''' Human-readable wifi status '''
    if s == network.STAT_IDLE:
        return "idle"
    if s == network.STAT_CONNECTING:
        return "connecting"
    if s == network.STAT_WRONG_PASSWORD:
        return "badpass"
    if s == network.STAT_NO_AP_FOUND:
        return "no ap"
    if s == network.CONNECT_FAIL:
        return "connfail"
    if s == network.GOT_IP:
        return "success"
    return str(s)


def timestamp() -> str:
    y, m, d, hh, mm, ss, *_ = time.localtime()
    return "%02d:%02d:%02d" % (hh, mm, ss)


def connect() -> str:
    ssid = secrets.wifi_ssid
    password = secrets.wifi_pass
    if wlan.isconnected():
        return wlan.ifconfig()[0]

    start_time = utime.time()
    last_activation = 0
    last_status = None
    while not wlan.isconnected():
        display_line("Wifi: %s\n%s" % (wifi_status(wlan.status()), timestamp()))
        if start_time < utime.time() - 3600:
            print("Giving up, rebooting")
            machine.reset()

        if last_activation < utime.time() - 60:
            print("Reset wifi chip")
            display_line("Wifi: reconnect")
            wlan.active(False)
            if last_activation:
                utime.sleep(1)
            wlan.active(True)
            wlan.connect(ssid, password)
            last_activation = utime.time()
        utime.sleep(1)

    try:
        url = 'http://crafty.local:8080/alive.txt'
        print('Trying HTTP request to %s' % url)
        requests.get(url, timeout=0.5)
    except Exception as e:
        pass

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
