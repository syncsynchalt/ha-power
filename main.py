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
    if s == network.STAT_CONNECT_FAIL:
        return "connfail"
    if s == network.STAT_GOT_IP:
        return "success"
    return str(s)


def timestamp() -> str:
    y, m, d, hh, mm, ss, *_ = time.localtime()
    return "%02d:%02d:%02d" % (hh, mm, ss)


def connect() -> str:
    ssid = secrets.wifi_ssid
    password = secrets.wifi_pass
    if wlan.isconnected():
        ip = wlan.ifconfig()[0]
        print('connected with ip %s' % ip)
        return ip

    start_time = utime.time()
    last_activation = 0
    last_status = None
    while not wlan.isconnected():
        display_line("Wifi: %s\n%s" % (wifi_status(wlan.status()), timestamp()))
        if last_activation < utime.time() - 60:
            display_line("Wifi: power down")
            wlan.active(False)
            utime.sleep(1)
            display_line("Wifi: power up")
            wlan.active(True)
            display_line("Wifi: reconnect")
            wlan.connect(ssid, password)
            last_activation = utime.time()
        utime.sleep(1)

    display_line("Wifi: connected")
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
    led.set_rgb(0, 0, 0)
    err_count = 0

    while True:
        try:
            connect()
            display_consumption()
            err_count = 0
        except Exception as e:
            if hasattr(e, 'message'):
                display_line('Err: %s' % e.message)
            else:
                display_line('%s: %s' % (type(e).__name__[:5], str(e)))
            print(str(e), e)
            err_count += 1

            if err_count >= 12:
                display_line('Resetting wifi')
                wlan.active(False)
                err_count = 0

        time.sleep(5)
