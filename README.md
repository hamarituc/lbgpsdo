Leo Bodnar GPSDO Configuration Utility
======================================

This project provides a set of command line utilities to calculate, analyze,
retrieve and update the configuration of Leo Bodnar GPSDO devices. The provided
tools support the following devices:

 * `lbgpsdo.py`
   * Classic Leo Bodnar GPSDO
   * Classic Leo Bodnar GPSDO mini
 * `lbe142x.py`
   * LBE-1421

Installation
------------

Keep `lbgpsdo_hid.py` beside both scripts. The classic, Mini and LBE-1421
tools share this small adapter for Python's two HID bindings.

On Debian or Ubuntu, install `python3-hid` with the system package
manager and use the system Python. With this binding both tools prefer
Linux `hidraw` when available so the udev rules below apply. If the
optional extension cannot load, they use the binding's `hid` backend.
Discovery and opening always use the same backend. An open failure
does not trigger a retry through a different driver.

Alternatively, install [`hidapi`](https://pypi.org/project/hidapi/) in a
fresh virtual environment. Pip selects a compatible version for your
Python interpreter. On systems with a matching wheel, no local compiler
or separate HIDAPI installation is needed.

```
$ virtualenv DIRECTORY
$ source DIRECTORY/bin/activate
$ python -m pip install -r requirements.txt
```

Existing installations using [`hid`](https://github.com/apmorton/pyhidapi)
with a system HIDAPI library remain supported. Both distributions provide
a module called `hid`. Install only one per environment. If switching from
`hid` to `hidapi`, create a fresh environment to avoid loading the old
module. Leave distribution-managed packages in place.

To check the installation without a connected clock, run the following
from the repository root with the same interpreter used for the tools.

```sh
python3 -m unittest discover -s tests -v
```

The suite tests both interfaces with simulated reports. If a binding is
installed it also checks that both scripts load the same backend, without
enumerating or opening devices. With no binding installed only the
installed-binding check is skipped.

Setup
-----

To access the device you need access permission to the device file. Placing
the file `99-lbgpsdo.rules` under `/etc/udev/rules.d` will ensure that your
systems `usb` group has access to the device.

If you do not already have a `usb` system group, you must create one and add
your username to the group

```
# groupadd -r -U ${USERNAME} usb
```

where `${USERNAME}` is your local username. Then you will need to re-login for
the changes to be applied.

Usage
-----

The tools provide a set of subcommands for different tasks. Call them
without specifying a subcommand to get a list of the available commands.

```
$ ./lbgpsdo.py 
usage: lbgpsdo.py [-h]
                  {list,l,status,s,detail,d,modify,m,backup,b,restore,r,identify,i,analyze,a,pll,p}
                  ...

positional arguments:
  {list,l,status,s,detail,d,modify,m,backup,b,restore,r,identify,i,analyze,a,pll,p}
    list (l)            List devices
    status (s)          Show lock status of a device
    detail (d)          Show details of a device
    modify (m)          Change configuration of a single device
    backup (b)          Save configuration of a device
    restore (r)         Restore configuration of a device
    identify (i)        Identify output channel of a device
    analyze (a)         Analyze a configuration
    pll (p)             Show PLL diagram

optional arguments:
  -h, --help            show this help message and exit
```

### LBE-142x series

#### Listing devices

The `list` command shows all connected devices.

```
$ ./lbe142x.py list
1dd2:2444 /dev/hidraw1      0C7BB80E7123  LBE-1421 GPSDO Locked Clock Source
```

The list contains the USB vendor and product IDs as well as the device path,
the serial number of the GPSDO and the product string.

#### Showing configuration

The `detail` command shows the configuration of a device. If more than one
device is connected, you must select the proper device by it's serial number
or device path.

```
$ ./lbe142x.py detail
Device information
------------------
VID, PID:     0x1dd2:0x2444
Device:       /dev/hidraw1
Product:      LBE-1421 GPSDO Locked Clock Source
Manufacturer: Leo Bodnar Electronics
S/N:          0C7BB80E7123
Firmware:     1.9

Device status
-------------
SAT lock:     LOCKED
PLL lock:     LOCKED
Antenna:      OK
Mode:         PLL

Output settings
---------------
Output 1:      10000000 Hz  level: NORMAL
Output 2:      25000000 Hz  level: NORMAL
```

#### Modify configuration

You can alter the configuration of a device by means of the `modify` command.
Specifiy the parameters to alter on the command line.

This command will set the Output channel to a frequency of 10MHz and channel 2
to 25MHz.

```
$ ./lbe142x.py modify --f1 10000000 --f2 25000000
```

To see the available parameters use the help feature of the command.

```
Configuration:
  --f1 HZ               Output 1 frequency
  --f2 HZ               Output 2 frequency
  --save                Save frequency to flash memory
  --pll                 Set PLL mode
  --fll                 Set FLL mode
  --out1-enable         Enable output 1
  --out1-disable        Disable output 1
  --pps-enable          Enable PPS signal on output 1
  --pps-disable         Disable PPS signal on output 1
  --nmea-enable         Enable NMEA signal on output 1
  --nmea-disable        Disable NMEA signal on output 1
  --level1-low          Output 1 drive low level
  --level1-normal       Output 1 drive normal level
  --out2-enable         Enable output 2
  --out2-disable        Disable output 2
  --level2-low          Output 2 drive low level
  --level2-normal       Output 2 drive normal level
  --gps-enable          Enable GPS receiver
  --gps-disable         Disable GPS receiver
  --sbas-enable         Enable SBAS receiver
  --sbas-disable        Disable SBAS receiver
  --galileo-enable      Enable Galileo receiver
  --galileo-disable     Disable Galileo receiver
  --beidou-enable       Enable Beidou receiver
  --beidou-disable      Disable Beidou receiver
  --glonass-enable      Enable GLONASS receiver
  --glonass-disable     Disable GLONASS receiver
  --dynamic-stationary  Stationary GNSS receiver model
  --dynamic-portable    Portable GNSS receiver model
  --dynamic-airborne    Airborne GNSS receiver model
```

#### Identify device

The `identify` command let the channels LEDs blink to identify the device.

```
$ ./lbe142x.py identify
```

### Classic GPSDO

Configuring the classic Leo Bodnar GPSDO requires a detailed unterstanding of
the internal PLL and the contraints for the different intermediate frequencies
and dividers.

#### Listing devices

The `list` command shows all connected devices.

```
$ ./lbgpsdo.py list
1dd2:2210 /dev/hidraw0      G42610  GPS Reference Clock
```

The list contains the USB vendor and product IDs as well as the device path,
the serial number of the GPSDO and the product string.

#### Showing status

The `status` command shows the status of all connected devices.

```
$ ./lbgpsdo.py status
G42610    /dev/hidraw0: SAT unlocked  PLL locked    Loss: 1
```

The output shows the lock status of satellite receiver and the PLL and contains
the number of instants where the satellite connection was lost.

If more than one device is present, you can limit the list to specific devices
by applying a filter based on the serial number or the device path.

```
$ ./lbgpsdo.py status -s G42610
G42610    /dev/hidraw0: SAT unlocked  PLL locked    Loss: 1
```

#### Showing configuration

The `detail` command shows the configuration of a device. If more than one
device is connected, you must select the proper device by it's serial number
or device path.

```
$ ./lbgpsdo.py detail
Device information
------------------
VID, PID:     0x1dd2:0x2210
Device:       /dev/hidraw0
Product:      GPS Reference Clock
Manufacturer: Leo Bodnar
S/N:          G42610
Firmware:     1.18

Device status
-------------
Loss count:   1
SAT lock:     unlocked
PLL lock:     LOCKED

Output settings
---------------
Output 1:     25.000 MHz
Output 2:     10.000 MHz
Phase:         0.000 °
Drive level:       8 mA

PLL settings
------------
N3     =       3  Input divider factor
N2_HS  =      10  Feedback divider factor
N2_LS  =     270
N1_HS  =       9  Output common divider factor
NC1_LS =      24  Output 1 divider factor
NC2_LS =      60  Output 2 divider factor
SKEW   =      +0  Clock skew
BWSEL  =      15  Loop bandwith code

Frequency plan
--------------
fin    =                         6000000 Hz     GPS reference frequency
f3     =    2000000/   1 Hz =    2000000 Hz     Phase detector frequency
fosc   = 5400000000/   1 Hz = 5400000000 Hz     Oscillator frequency
fout1  =   25000000/   1 Hz =   25000000 Hz     Output 1 frequency
fout2  =   10000000/   1 Hz =   10000000 Hz     Output 2 frequency
phase  =          0/   1 s  =      0.000 s      Phase offset output 1 --> 2
       =          0/   1 °  =      0.000 °      Phase angle w.r.t output 2
pres   =          5/   3 ns =      1.667 ns     Phase offset resolution
       =          6/   1 °  =      6.000 °
```

#### Modify configuration

You can alter the configuration of a device by means of the `modify` command.
Specifiy the parameters to alter on the command line.

This command will set the Output channel 1 divider to 12 and disable Output
channel 2.

```
$ ./lbgpsdo.py modify --nc1-ls 12 --disable-out2
```

To see the available parameters use the help feature of the command.

```
Configuration:
  --fin HZ              GPS reference frequency
  --n3 N                Input divider factor
  --n2-hs N             Feedback divider factor (high speed)
  --n2-ls N             Feedback divider factor (low speed)
  --n1-hs N             Output divider factor (high speed)
  --nc1-ls N            Output 1 divider factor (low speed)
  --nc2-ls N            Output 2 divider factor (low speed)
  --skew N              Output 2 clock skew
  --bw MODE             Bandwidth mode
  --enable-out1         Enable output 1
  --disable-out1        Disable output 1
  --enable-out2         Enable output 2
  --disable-out2        Disable output 2
  --level CURRENT       Output drive level in mA
```

To check the effect of your changes, append the `--show-freq` parameter. By
appending `--pretend` the changes are only shown, but not uploaded to the
device.

If you specify an invalid configuration an error is written out.

```
$ ./lbgpsdo.py modify --nc1-ls 13 --disable-out2
Parameter error:
nc1_ls: Output 1 divider NC1_LS must be 1 or even.
```

#### Backup and restore configuration

You can save the configuration of a device by means of the `backup` command.

```
$ ./lbgpsdo.py backup --output-file save.json
```

It will produce a JSON file containing the configuration.

```
{
  "out1": true,
  "out2": false,
  "level": 0,
  "fin": 6000000,
  "n3": 3,
  "n2_hs": 10,
  "n2_ls": 270,
  "n1_hs": 9,
  "nc1_ls": 12,
  "nc2_ls": 60,
  "skew": 0,
  "bw": 15
}
```

You can even modifiy the file yourself with a text editor.

To restore the configuration use the `restore` command.

```
$ ./lbgpsdo.py restore --input-file save.json
```

#### Identify channels

The `identify` command let the channels LED blink. The channel must be enabled.

```
$ ./lbgpsdo.py identify --out1
```

Resume to normal operation by using the `--off` parameter.

```
$ ./lbgpsdo.py identify --off
```

#### Analyzing configurations

Even without a GPSDO device connected you can prepare a configuration by means
of the `analyze` command. The command computes the frequency plan based on the
specified parameters. You don't have to start with a whole parameter set.
Values which cannot be computed will be left undefined.

```
$ ./lbgpsdo.py analyze --fin 5000000 --n3 5 --n2-hs 11 --n2-ls 450
Output settings
---------------
Output 1:
Output 2:
Phase:
Drive level:       8 mA

PLL settings
------------
N3     =       5  Input divider factor
N2_HS  =      11  Feedback divider factor
N2_LS  =     450
N1_HS  =     ---  Output common divider factor
NC1_LS =     ---  Output 1 divider factor
NC2_LS =     ---  Output 2 divider factor
SKEW   =      +0  Clock skew
BWSEL  =      15  Loop bandwith code

Frequency plan
--------------
fin    =                         5000000 Hz     GPS reference frequency
f3     =    1000000/   1 Hz =    1000000 Hz     Phase detector frequency
fosc   = 4950000000/   1 Hz = 4950000000 Hz     Oscillator frequency
fout1  =                --- =           ---  !! Output 1 frequency
fout2  =                --- =           ---  !! Output 2 frequency
phase  =                --- =           ---     Phase offset output 1 --> 2
       =                --- =           ---     Phase angle w.r.t output 2
pres   =                --- =           ---     Phase offset resolution
       =                --- =           ---

Errors
------
n1_hs:  Output common divider N1_HS undefined.
nc1_ls: Output 1 divider NC1_LS undefined.
nc2_ls: Output 2 divider NC2_LS undefined.
fout1:  Output 1 frequency undefined.
fout2:  Output 2 frequency undefined.
```

You can load a backup file with the `--input-file` parameter to initialize the
parameters before changes are applied. Although the command is designed to work
without a device, you can load the configuration directly from a device using
the `--input-device` parameter.

You can export the computed frequency plan to a file or a device by using the
`--output-file` or `--output-device` parameters. It is only possible to read
an write to the same device.

The `analyze` command is thus a more general version of the `modify`, `backup`
and `restore` commands.

#### Miscellaneous

The `pll` command shows a diagram of the PLL together with the constraints of
the intermediate frequencies. It outputs just static text an doesn't acces
any device.

```
$ ./lbgpsdo.py pll
  fin          f3   +-------+                                       fout1  
------> ÷ N3 -----> |       |   fosc                 +-> ÷ NC1_LS -------->
                    |  PLL  | --------+--> ÷ N1_HS --|                     
          +-------> |       |         |              +-> ÷ NC2_LS -------->
          |         +-------+         |                             fout2  
          |                           |                                    
          +-- ÷ N2_LS <--- ÷ N2_HS <--+                                    

fin   =                                   10.000 kHz ...  16.000 MHz
f3    = fin / N3                       =  10.000 kHz ...   2.000 MHz
fosc  = fin * (N2_LS * N2_HS) / N3     =   4.850 GHz ...   5.670 GHz
fout1 = fosc / (N1_HS * NC1_LS)        = 450.000 Hz  ... 808.000 MHz
fout2 = fosc / (N1_HS * NC2_LS)        = 450.000 Hz  ... 808.000 MHz
```

### Frequency Limit

The datasheet specifies limits for the intermediate frequencies. However it
was reported, the clock performs well even outside these limits. The parameter
`--ignore-freq-limits` skips the internal checks of these limits whenever a
configuration is written to the device or exported into a file (commands
`modify`, `backup`, `restore`, `analyze`). The limit violations are still shown
in the diagnostic output.

### Future plans

It is planned to extend the tool by a `compute` command which determins all
settings from specified output frequencies.

Acknowledgements
----------------

Thanks to the Leo Bodnar techical support for providing details information.
See

 * <https://github.com/simontheu/lb-gps-linux>
 * <https://github.com/simontheu/lbe-1420>
 * <https://github.com/bvernoux/lbe-142x>

for further configuration utilities.
