import colorsys
import random

from openrazer.client import DeviceManager
from openrazer.client import constants as razer_constants
from pynput.keyboard import Listener
import sys
import threading
import time

# Reads our csv file that has our key/light mappings
def read_config_csv(config_location):
    keys_and_matrix_location = []
    with open(config_location) as f:
        for line in f:

            # Grab the records in our file
            lines = line.split(",")
            if len(lines[0]) == 2:
                continue

            # Code to fix some funny keys
            if lines[0] == "key.comma":
                lines[0] = ","
            if "Key" in lines[0]:
                lines[0] = lines[0].strip("'")
            keys_and_matrix_location.append((lines[0], (int(lines[1]), int(lines[2].rstrip("\n")))))

    return keys_and_matrix_location

# This is the function that handles animating the key. Takes a device, a list of colors, and the led location
def wave_reactive_key(device, rainbow_colors, row, col):
    print("Handling key for values: {0}, {1}", row, col)

    # Set key color, and then wait 1/20th of a second
    for color in rainbow_colors:
        device.fx.advanced.matrix[row, col] = color
        device.fx.advanced.draw()
        time.sleep(1 / 20)

    # After all keys are displayed, go back to our background color
    device.fx.advanced.matrix[row, col] = (255, 183, 197)
    device.fx.advanced.draw()


# Generates a color gradient in rgb for keycolor
def generate_rainbow_colors(num_colors):
    rainbow_colors = []
    for i in range(num_colors):
        hue = i / num_colors
        r, g, b = colorsys.hsv_to_rgb(hue, 1, 1)
        rainbow_colors.append((int(r * 255), int(g * 255), int(b * 255)))

    return rainbow_colors

# This is used to get the keyboard later
device_manager = DeviceManager()

# If we don't do this and we have something like a mouse also plugged in, it could mess with the colored mouse
device_manager.sync_effects = False;

# Gets key mapping information (see the csv file), generates the 7 colors of the rainbow (TODO: make that one a little better), and grab the current device (our keyboard)
mapping_information = read_config_csv("/home/kdempsey/Desktop/keyboardlayout.csv")
rainbow_colors_for_keys = generate_rainbow_colors(7)
current_device = device_manager.devices[0]

# This is for handling the keyboard animation
threads = []

# We use this for when a key gets pressed
def on_press_custom(key):
    print(key)
    print(str(key).lower())

    # Checks to see which keys correspond to which light
    for individual_map_info in mapping_information:

        # Check to see if we have found a key/light pair
        if str(key).lower() == individual_map_info[0].lower():
            print("Key press found! Values: {0}, {1}, {2}", individual_map_info[0], individual_map_info[1][0], individual_map_info[1][1])

            # Runs the animation for the pressed key in the background
            t = threading.Thread(target=wave_reactive_key, args=(current_device, rainbow_colors_for_keys, individual_map_info[1][0], individual_map_info[1][1]))
            t.start()
            threads.append(t)
        else:
            continue



# Just so we know...
print("Everything Worked!")

try:

    # Set all the rows to a pretty pink color
    rows, cols = device_manager.devices[0].fx.advanced.rows, device_manager.devices[0].fx.advanced.cols
    for row in range(rows):
        for col in range(cols):
            device_manager.devices[0].fx.advanced.matrix[row, col] = (255, 183, 197)
    device_manager.devices[0].fx.advanced.draw

    # And add the listener so that we're good to go!
    with Listener(on_press = on_press_custom) as listener:
        listener.join()


except KeyboardInterrupt:
    for t in threads:
        t.join()

    device_manager.devices[0].fx.advanced.restore()
    sys.exit(0)

