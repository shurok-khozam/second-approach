# MainProject

## Run only Mininet network

Go to `network` directory and execute:
```shell
sudo python3 EntryPoint.py -mr
```

### With a predifined server

```shell
sudo python3 EntryPoint.py -s [hs] -mr
```

### With a predifined server and attacker

```shell
sudo python3 EntryPoint.py -s [hs] -a [h5] -mr
```

### Using unified BW for hosts

```shell
sudo python3 EntryPoint.py -uhb -mr
```

### Using unified BW for controlled switches

```shell
sudo python3 EntryPoint.py -usb -mr
```

### Open Xterm of a host

```shell
xterm h1
```

### Starting TCP server

URL: http://localhost:5000/reset-tcp-receivers


### Sending TCP flow

From host "h3" to server "hs" for 30 seconds

URL: http://localhost:5000/start-tcp-flow/h3/hs/30000

### Starting attack

From attacker "h5" to server "hs"

Possible attack types:
- ICMP
- TCP
- UDP
- SYN

URL: http://localhost:5000/start-mhddos/h5/hs/TCP

### Stopping attack

From attacker "h5" to server "hs"

URL: http://localhost:5000/stop-mhddos/h5/hs

## Run the whole project

Go to `reinforcement` directory and execute:
```shell
sudo python3 Main.py
```

### Run with custom attacker

For example, `h3` here is the attacker:
```shell
sudo python3 Main.py -a [h3]
```

### Run with manually controlled actions

A prompt would ask the user to enter action's index at each step.
```shell
sudo python3 Main.py -c
```

### Run with manually prefilled actions

Prefilled actions file `prefilled-actions.txt` should be filled in advance:
```shell
sudo python3 Main.py -pfa
```

Contents of `prefilled-actions.txt` could be one of the following:
- `NOTHING` for do nothing action.
- `bw:[target_switch]:[destination_switch]:[decrease/increase]` for bandwidth changing where:
  - `[target_switch]` is the target switch
  - `[destination_switch]` is the destination switch
  - `[decrease/increase]` where `0` is for decrease, `1` for increase
- `redirect:[host_name]:through:[switch_name]` for flow redirection where:
  - `[host_name]` is the host whose the flow needs to be redirected
  - `[switch_name]` is the switch that the flow needs to pass through (in addition to default switch)

### Run with predefined actions

```shell
sudo python3 Main.py -pfa -a [h5]
```
