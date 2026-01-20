# Mininet
from mininet.link import TCLink
from mininet.net import Mininet
from mininet.node import Controller, OVSSwitch, CPULimitedHost
from mininet.link import  Link,OVSLink
from mininet.term import makeTerm
from mininet.topo import Topo
from mininet.cli import CLI
from mininet.log import setLogLevel, info
import random
from decimal import Decimal
import subprocess
import Shared as shared

class NetworkTopo( Topo ):

    def generate_host_cpu(self, host):
        global GLOBALS
        if host in GLOBALS.servers:
            return 3
        elif host in GLOBALS.attackers:
            return 3
        else:
            return 1

    def generate_host_bw(self, host):
        global GLOBALS
        if host in GLOBALS.servers:
            # TODO: 26/11 => Minimizing BW s0 <-> hs ( *6 ==> *4 ==> *3) ==> Variable in GLOBALS.max_server_bw
            return GLOBALS.max_server_bw
        else:
            r = 0
            if host in GLOBALS.attackers:
                # TODO: 17/12 => BW attacker = BW Server
                # return GLOBALS.max_server_bw # TODO: 22/01/2024
                r = float((Decimal(random.randint(15, 20)) * Decimal('0.3')) + Decimal('0.1'))
            elif (GLOBALS.unified_host_bandwidth is not None):
                r = GLOBALS.unified_host_bandwidth
            else:
                r = float((Decimal(random.randint(2, 11)) * Decimal('0.3')) + Decimal('0.1')) # 0.7 --> 3.1
            info(f"*** Init host {host} with bw = {r}  ***\n")
            return r

    def generate_switch_bw(self, switch, dst, attacker_default_switch=''):
        global GLOBALS
        r = 0
        if (GLOBALS.unified_switch_bandwidth is not None):
            r = GLOBALS.unified_switch_bandwidth
        else:
            if switch == 's0':
                # r = float((Decimal(random.randint(4, 10)) * Decimal('0.3')) + Decimal('0.1'))  # 1.3 --> 3.1
                # TODO: 17/12 => Customizing first attackers BW
                if False and attacker_default_switch == dst: # TODO: 22/01/2024
                    return GLOBALS.max_server_bw
                else:
                    # TODO: 17/12 => BW [1, 3.1]
                    r = float((Decimal(random.randint(3, 10)) * Decimal('0.3')) + Decimal('0.1'))  # 1 --> 3.1
            else:
                r = float((Decimal(random.randint(16, 30)) * Decimal('0.3')) + Decimal('0.1'))  # 4.9 --> 9.1

        info(f"*** Init switch {switch} {dst} with bw = {r}  ***\n")
        return r

    def build( self, **_opts ):
        global GLOBALS
        info( "*** Creating switches\n" )

        # Server switch
        s0 = self.addSwitch('s0')

        GLOBALS.controlled_switches_list = ['s101', 's102', 's103', 's104']
        GLOBALS.router_switches_list = ['s1', 's2', 's3', 's4', 's5', 's6']
        GLOBALS.client_hosts_list = ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']
        host_default_switch_relation = {
            'h1': {
                'default_path_switch': 's101'
            },
            'h2': {
                'default_path_switch': 's102'
            },
            'h3': {
                'default_path_switch': 's102'
            },
            'h4': {
                'default_path_switch': 's103'
            },
            'h5': {
                'default_path_switch': 's104'
            },
            'h6': {
                'default_path_switch': 's104'
            }
        }
        for switch in GLOBALS.controlled_switches_list:
            switch_node = self.addSwitch(switch)

        for switch in GLOBALS.router_switches_list:
            switch_node = self.addSwitch(switch)

        attacker_default_switch = host_default_switch_relation[GLOBALS.attackers[0]]['default_path_switch']

        s0_bandwidthes = {
            's0-s101': self.generate_switch_bw("s0", 's101', attacker_default_switch),
            's0-s102': self.generate_switch_bw("s0", 's102', attacker_default_switch),
            's0-s103': self.generate_switch_bw("s0", 's103', attacker_default_switch),
            's0-s104': self.generate_switch_bw("s0", 's104', attacker_default_switch)
        }

        switches_bandwidthes = {
            's101-s102': self.generate_switch_bw("s101", 's102'),
            's101-s103': self.generate_switch_bw("s101", 's103'),
            's101-s104': self.generate_switch_bw("s101", 's104'),

            's102-s103': self.generate_switch_bw("s102", 's103'),
            's102-s104': self.generate_switch_bw("s102", 's104'),

            's103-s104': self.generate_switch_bw("s103", 's104'),
        }
        switches_bandwidthes['s102-s101'] = switches_bandwidthes['s101-s102']
        switches_bandwidthes['s103-s101'] = switches_bandwidthes['s101-s103']
        switches_bandwidthes['s104-s101'] = switches_bandwidthes['s101-s104']

        switches_bandwidthes['s103-s102'] = switches_bandwidthes['s102-s103']
        switches_bandwidthes['s104-s102'] = switches_bandwidthes['s102-s104']

        switches_bandwidthes['s104-s103'] = switches_bandwidthes['s103-s104']

        hosts_bandwidthes = {}
        hosts_bandwidthes['hs'] = self.generate_host_bw("hs")
        for host in GLOBALS.client_hosts_list:
            hosts_bandwidthes[host] = self.generate_host_bw(host)

        GLOBALS.network_spec['switches'] = {
            's0': {
                'ports': [
                    's0-eth0',
                    's0-eth101',
                    's0-eth102',
                    's0-eth103',
                    's0-eth104',
                    's0-eth6',
                ],
                'connections': {
                    's101': {
                        'src_int': 's0-eth101',
                        'dst_int': 's101-eth0',
                        'bw': f'{s0_bandwidthes["s0-s101"]}',
                    },
                    's102': {
                        'src_int': 's0-eth102',
                        'dst_int': 's102-eth0',
                        'bw': f'{s0_bandwidthes["s0-s102"]}',
                    },
                    's103': {
                        'src_int': 's0-eth103',
                        'dst_int': 's103-eth0',
                        'bw': f'{s0_bandwidthes["s0-s103"]}',
                    },
                    's104': {
                        'src_int': 's0-eth104',
                        'dst_int': 's104-eth0',
                        'bw': f'{s0_bandwidthes["s0-s104"]}',
                    }
                }
            },
            's101': {
                'ports': [
                    's101-eth0',
                    's101-eth1',
                    's101-eth102',
                    's101-eth103',
                    's101-eth104'
                ],
                'connections': {
                    's0': {
                        'src_int': 's101-eth0',
                        'dst_int': 's0-eth101',
                        'bw': f'{s0_bandwidthes["s0-s101"]}',
                    },
                    's102': {
                        'src_int': 's101-eth102',
                        'dst_int': 's102-eth101',
                        'bw': f'{switches_bandwidthes["s101-s102"]}',
                         },
                    's103': {
                        'src_int': 's101-eth103',
                        'dst_int': 's103-eth101',
                        'bw': f'{switches_bandwidthes["s101-s103"]}',
                    },
                    's104': {
                        'src_int': 's101-eth104',
                        'dst_int': 's104-eth101',
                        'bw': f'{switches_bandwidthes["s101-s104"]}'
                    }
                }
            },
            's102': {
                'ports': [
                    's102-eth0',
                    's102-eth2',
                    's102-eth3',
                    's102-eth101',
                    's102-eth103',
                    's102-eth104'
                ],
                'connections': {
                    's0': {
                        'src_int': 's102-eth0',
                        'dst_int': 's0-eth102',
                        'bw': f'{s0_bandwidthes["s0-s102"]}',
                    },
                    's101': {
                        'src_int': 's102-eth101',
                        'dst_int': 's101-eth102',
                        'bw': f'{switches_bandwidthes["s102-s101"]}',
                    },
                    's103': {
                        'src_int': 's102-eth103',
                        'dst_int': 's103-eth102',
                        'bw': f'{switches_bandwidthes["s102-s103"]}',
                    },
                    's104': {
                        'src_int': 's102-eth104',
                        'dst_int': 's104-eth102',
                        'bw': f'{switches_bandwidthes["s102-s104"]}'
                    }
                }
            },
            's103': {
                'ports': [
                    's103-eth0',
                    's103-eth4',
                    's103-eth101',
                    's103-eth102',
                    's103-eth104'
                ],
                'connections': {
                    's0': {
                        'src_int': 's103-eth0',
                        'dst_int': 's0-eth103',
                        'bw': f'{s0_bandwidthes["s0-s103"]}',
                     },
                    's101': {
                        'src_int': 's103-eth101',
                        'dst_int': 's101-eth103',
                        'bw': f'{switches_bandwidthes["s103-s101"]}',
                    },
                    's102': {
                        'src_int': 's103-eth102',
                        'dst_int': 's102-eth103',
                        'bw': f'{switches_bandwidthes["s103-s102"]}',
                    },
                    's104': {
                        'src_int': 's103-eth104',
                        'dst_int': 's104-eth103',
                        'bw': f'{switches_bandwidthes["s103-s104"]}'
                    }
                }
            },
            's104': {
                'ports': [
                    's104-eth0',
                    's104-eth5',
                    's104-eth6',
                    's104-eth101',
                    's104-eth102',
                    's104-eth103'
                ],
                'connections': {
                    's0': {
                        'src_int': 's104-eth0',
                        'dst_int': 's0-eth104',
                        'bw': f'{s0_bandwidthes["s0-s104"]}',
                    },
                    's101': {
                        'src_int': 's104-eth101',
                        'dst_int': 's101-eth104',
                        'bw': f'{switches_bandwidthes["s104-s101"]}',
                    },
                    's102': {
                        'src_int': 's104-eth102',
                        'dst_int': 's102-eth104',
                        'bw': f'{switches_bandwidthes["s104-s102"]}',
                    },
                    's103': {
                        'src_int': 's104-eth103',
                        'dst_int': 's103-eth104',
                        'bw': f'{switches_bandwidthes["s104-s103"]}',
                    }
                }
            },
            's1': {
                'connections': {
                    's101': {
                        'src_int': 's1-eth101',
                        'dst_int': 's101-eth1',
                        'bw': f'{hosts_bandwidthes["h1"]}',
                        'id': 1,
                        'connected': True,
                    }
                },
                'ports': [
                    's1-eth0',
                    's1-eth101'
                ]
            },
            's2': {
                'connections': {
                    's102': {
                        'src_int': 's2-eth102',
                        'dst_int': 's102-eth2',
                        'bw': f'{hosts_bandwidthes["h2"]}',
                        'id': 2,
                        'connected': True,
                    }
                },
                'ports': [
                    's2-eth0',
                    's2-eth102'
                ]
            },
            's3': {
                'connections': {
                    's102': {
                        'src_int': 's3-eth102',
                        'dst_int': 's102-eth3',
                        'bw': f'{hosts_bandwidthes["h3"]}',
                        'id': 1,
                        'connected': True,
                    }
                },
                'ports': [
                    's3-eth0',
                    's3-eth102'
                ]
            },
            's4': {
                'connections': {
                    's103': {
                        'src_int': 's4-eth103',
                        'dst_int': 's103-eth4',
                        'bw': f'{hosts_bandwidthes["h4"]}',
                        'id': 2,
                        'connected': True,
                    }
                },
                'ports': [
                    's4-eth0',
                    's4-eth103'
                ]
            },
            's5': {
                'connections': {
                    's104': {
                        'src_int': 's5-eth104',
                        'dst_int': 's104-eth5',
                        'bw': f'{hosts_bandwidthes["h5"]}',
                        'id': 3,
                        'connected': True,
                    }
                },
                'ports': [
                    's5-eth0',
                    's5-eth104'
                ]
            },
            's6': {
                'connections': {
                    's104': {
                        'src_int': 's6-eth104',
                        'dst_int': 's104-eth6',
                        'bw': f'{hosts_bandwidthes["h6"]}',
                        'id': 3,
                        'connected': True,
                    }
                },
                'ports': [
                    's6-eth0',
                    's6-eth104'
                ]
            }
        }

        info( "*** Creating hosts\n" )

        hs = self.addHost('hs', ip="10.0.1.101/16", cpu=self.generate_host_cpu('hs'), mac='00:00:00:00:01:00')
        for i in range(1, len(GLOBALS.client_hosts_list) + 1):
            host = GLOBALS.client_hosts_list[i - 1]
            host_node = self.addHost(host, ip=f"10.0.1.{i}/16", cpu=self.generate_host_cpu(host), mac=f'00:00:00:00:00:0{i}')

        GLOBALS.network_spec['hosts'] = {
            'hs': {
                'ip': '10.0.1.101',
                'router_switch': 's0',
                'src_int': 'hs-eth0',
                'dst_int': 's0-eth0',
                'connected': True,
                'bw': f'{hosts_bandwidthes["hs"]}',
                'mac': '00:00:00:00:01:00'
            },
            'h1':{
                'ip':'10.0.1.1',
                'src_int': 'h1-eth0',
                'router_switch': 's1',
                'dst_int': 's1-eth0',
                'connected': True,
                'bw': f'{hosts_bandwidthes["h1"]}',
                'mac': '00:00:00:00:00:01',
                'current_path': {
                    's101': True,
                    's102': False,
                    's103': False,
                    's104': False
                },
                'default_path_switch': host_default_switch_relation['h1']['default_path_switch']
            },
            'h2': {
                'ip': '10.0.1.2',
                'src_int': 'h2-eth0',
                'dst_int': 's2-eth0',
                'router_switch': 's2',
                'connected': True,
                'bw': f'{hosts_bandwidthes["h2"]}',
                'mac': '00:00:00:00:00:02',
                'current_path': {
                    's101': False,
                    's102': True,
                    's103': False,
                    's104': False
                },
                'default_path_switch': host_default_switch_relation['h2']['default_path_switch']
            },
            'h3': {
                'ip': '10.0.1.3',
                'src_int': 'h3-eth0',
                'dst_int': 's3-eth0',
                'router_switch': 's3',
                'connected': True,
                'bw': f'{hosts_bandwidthes["h3"]}',
                'mac': '00:00:00:00:00:03',
                'current_path': {
                    's101': False,
                    's102': True,
                    's103': False,
                    's104': False
                },
                'default_path_switch': host_default_switch_relation['h3']['default_path_switch']
            },
            'h4': {
                'ip': '10.0.1.4',
                'src_int': 'h4-eth0',
                'dst_int': 's4-eth0',
                'router_switch': 's4',
                'connected': True,
                'bw': f'{hosts_bandwidthes["h4"]}',
                'mac': '00:00:00:00:00:04',
                'current_path': {
                    's101': False,
                    's102': False,
                    's103': True,
                    's104': False
                },
                'default_path_switch': host_default_switch_relation['h4']['default_path_switch']
            },
            'h5': {
                'ip': '10.0.1.5',
                'src_int': 'h5-eth0',
                'dst_int': 's5-eth0',
                'router_switch': 's5',
                'connected': True,
                'bw': f'{hosts_bandwidthes["h5"]}',
                'mac': '00:00:00:00:00:05',
                'current_path': {
                    's101': False,
                    's102': False,
                    's103': True,
                    's104': False
                },
                'default_path_switch': host_default_switch_relation['h5']['default_path_switch']
            },
            'h6': {
                'ip': '10.0.1.6',
                'src_int': 'h6-eth0',
                'dst_int': 's6-eth0',
                'router_switch': 's6',
                'connected': True,
                'bw': f'{hosts_bandwidthes["h6"]}',
                'mac': '00:00:00:00:00:06',
                'current_path': {
                    's101': False,
                    's102': False,
                    's103': False,
                    's104': True
                },
                'default_path_switch': host_default_switch_relation['h6']['default_path_switch']
            }
        }

        info( "*** Creating links\n")

        max_switch_queue_size = 10000000
        max_host_queue_size = 10000000

        for src_switch in GLOBALS.controlled_switches_list:
            info(f"*** Init link {src_switch}({GLOBALS.network_spec['switches'][src_switch]['connections']['s0']['src_int']}) --> s0({GLOBALS.network_spec['switches'][src_switch]['connections']['s0']['dst_int']}) with bw = {float(GLOBALS.network_spec['switches'][src_switch]['connections']['s0']['bw'])}  ***\n")
            self.addLink(src_switch, s0, intfName1=GLOBALS.network_spec['switches'][src_switch]['connections']['s0']['src_int'], intfName2=GLOBALS.network_spec['switches'][src_switch]['connections']['s0']['dst_int'], bw=float(GLOBALS.network_spec['switches'][src_switch]['connections']['s0']['bw']), max_queue_size=max_switch_queue_size)

        for src_switch_index in range(len(GLOBALS.controlled_switches_list) - 1):
            for dst_switch_index in range(src_switch_index + 1, len(GLOBALS.controlled_switches_list)):
                src_switch = GLOBALS.controlled_switches_list[src_switch_index]
                dst_switch = GLOBALS.controlled_switches_list[dst_switch_index]
                src_interface = shared.get_interface_name(src_switch, dst_switch)
                dst_interface = shared.get_interface_name(dst_switch, src_switch)
                info(f"*** Init link {src_switch}({src_interface}) --> {dst_switch}({dst_interface}) with bw = {float(GLOBALS.network_spec['switches'][src_switch]['connections'][dst_switch]['bw'])}  ***\n")
                self.addLink(src_switch, dst_switch, intfName1=src_interface, intfName2=dst_interface, bw=float(GLOBALS.network_spec['switches'][src_switch]['connections'][dst_switch]['bw']), max_queue_size=max_switch_queue_size)

        for src_switch in GLOBALS.router_switches_list:
            for dst_switch in (GLOBALS.network_spec['switches'][src_switch]['connections']).keys():
                info(f"*** Init link {src_switch}({GLOBALS.network_spec['switches'][src_switch]['connections'][dst_switch]['src_int']}) --> {dst_switch}({GLOBALS.network_spec['switches'][src_switch]['connections'][dst_switch]['dst_int']}) with bw = {float(GLOBALS.network_spec['switches'][src_switch]['connections'][dst_switch]['bw'])}  ***\n")
                self.addLink(src_switch, dst_switch, intfName1=GLOBALS.network_spec['switches'][src_switch]['connections'][dst_switch]['src_int'], intfName2=GLOBALS.network_spec['switches'][src_switch]['connections'][dst_switch]['dst_int'], bw=float(GLOBALS.network_spec['switches'][src_switch]['connections'][dst_switch]['bw']), max_queue_size=max_switch_queue_size)

        info(f"*** Init link hs({GLOBALS.network_spec['hosts']['hs']['src_int']}) --> s0({GLOBALS.network_spec['hosts']['hs']['dst_int']}) with bw = {float(GLOBALS.network_spec['hosts']['hs']['bw'])}  ***\n")
        self.addLink(s0, hs, intfName1=GLOBALS.network_spec['hosts']['hs']['dst_int'], intfName2=GLOBALS.network_spec['hosts']['hs']['src_int'], params2={'ip': "10.0.1.101/16"}, bw=float(GLOBALS.network_spec['hosts']['hs']['bw']), max_queue_size=max_host_queue_size)

        for i in range(1, 7):
            host = f'h{i}'
            switch = f's{i}'
            info(f"*** Init link {host}({GLOBALS.network_spec['hosts'][host]['src_int']}) --> {switch}({GLOBALS.network_spec['hosts'][host]['dst_int']}) with bw = {float(GLOBALS.network_spec['hosts'][host]['bw'])}  ***\n")
            self.addLink(switch, host, intfName1=GLOBALS.network_spec['hosts'][host]['dst_int'], intfName2=GLOBALS.network_spec['hosts'][host]['src_int'], params2={'ip': f"10.0.1.{i}/16"}, bw=float(GLOBALS.network_spec['hosts'][host]['bw']), max_queue_size=max_host_queue_size)

def run_mininet(_GLOBALS):
    global GLOBALS
    GLOBALS = _GLOBALS

    # Clean Mininet context
    process = subprocess.Popen("mn -c", shell=True, stdout=subprocess.PIPE)
    process.wait()

    topo = NetworkTopo()
    GLOBALS.net = Mininet(topo=topo, controller=None, switch=OVSSwitch, waitConnected=False, link=TCLink, host=CPULimitedHost)

    # Create a NAT network connected to s1 (first created switch)
    GLOBALS.net.addNAT().configDefault()

    GLOBALS.net.start()

    info("*** Testing network\n")
    # GLOBALS.net.pingAll()

    for src_switch in GLOBALS.router_switches_list:
        for dst_switch in (GLOBALS.network_spec['switches'][src_switch]['connections']).keys():
            if not GLOBALS.network_spec["switches"][src_switch]['connections'][dst_switch]["connected"]:
                shared.turn_down_link(src_switch, GLOBALS.network_spec['switches'][src_switch]['connections'][dst_switch]['src_int'],
                                      dst_switch, GLOBALS.network_spec["switches"][src_switch]['connections'][dst_switch]["dst_int"])

    if not GLOBALS.manual_receivers:
        host_name = 'hs'
        # Creating DITG Receiver in Host -a {shared.get_host_status(host_name)['ip']}
        terminal = makeTerm(GLOBALS.net[host_name], title=f"Host {host_name} DITG-Receiver", cmd=f"nice -n -20 {GLOBALS.ditg_directory}/ITGRecv")
        GLOBALS.net.terms += terminal
        GLOBALS.ditg_receivers.append(terminal)

    for switch in GLOBALS.net.switches:
        print("Switch: ", switch.name)
        GLOBALS.switch_interface_port_mapping[switch.name] = {}
        print("port \t\t intf")
        for interface in switch.ports.keys():
            port = switch.ports[interface]
            print(switch.ports[interface], "\t\t", interface)
            GLOBALS.switch_interface_port_mapping[switch.name][f"{interface}"] = port
    print(GLOBALS.switch_interface_port_mapping)

    # ARP Rules
    # s0
    info(GLOBALS.net['s0'].cmd(shared.get_ovs_add_flow_cmd('s0', f'priority=2,dl_type=0x806,nw_proto=1,actions=flood')))

    # Controlled switches
    # s101
    info(GLOBALS.net['s101'].cmd(shared.get_ovs_add_flow_cmd('s101', f'in_port={GLOBALS.switch_interface_port_mapping["s101"]["s101-eth0"]},priority=499,dl_type=0x806,nw_proto=1,actions=output:{GLOBALS.switch_interface_port_mapping["s101"]["s101-eth1"]}')))
    info(GLOBALS.net['s101'].cmd(shared.get_ovs_add_flow_cmd('s101', f'in_port={GLOBALS.switch_interface_port_mapping["s101"]["s101-eth1"]},priority=499,dl_type=0x806,nw_proto=1,actions=output:{GLOBALS.switch_interface_port_mapping["s101"]["s101-eth0"]}')))
    info(GLOBALS.net['s101'].cmd(shared.get_ovs_add_flow_cmd('s101', f'in_port={GLOBALS.switch_interface_port_mapping["s101"]["s101-eth102"]},priority=499,dl_type=0x806,nw_proto=1,actions=output:{GLOBALS.switch_interface_port_mapping["s101"]["s101-eth0"]}')))
    info(GLOBALS.net['s101'].cmd(shared.get_ovs_add_flow_cmd('s101', f'in_port={GLOBALS.switch_interface_port_mapping["s101"]["s101-eth103"]},priority=499,dl_type=0x806,nw_proto=1,actions=output:{GLOBALS.switch_interface_port_mapping["s101"]["s101-eth0"]}')))
    info(GLOBALS.net['s101'].cmd(shared.get_ovs_add_flow_cmd('s101', f'in_port={GLOBALS.switch_interface_port_mapping["s101"]["s101-eth104"]},priority=499,dl_type=0x806,nw_proto=1,actions=output:{GLOBALS.switch_interface_port_mapping["s101"]["s101-eth0"]}')))
    info(GLOBALS.net['s101'].cmd(shared.get_ovs_add_flow_cmd('s101', f'priority=0,dl_type=0x806,nw_proto=1,actions=flood')))
    # s102
    info(GLOBALS.net['s102'].cmd(shared.get_ovs_add_flow_cmd('s102', f'in_port={GLOBALS.switch_interface_port_mapping["s102"]["s102-eth0"]},priority=499,dl_type=0x806,nw_proto=1,actions=output:{GLOBALS.switch_interface_port_mapping["s102"]["s102-eth2"]},output:{GLOBALS.switch_interface_port_mapping["s102"]["s102-eth3"]}')))
    info(GLOBALS.net['s102'].cmd(shared.get_ovs_add_flow_cmd('s102', f'in_port={GLOBALS.switch_interface_port_mapping["s102"]["s102-eth2"]},priority=499,dl_type=0x806,nw_proto=1,actions=output:{GLOBALS.switch_interface_port_mapping["s102"]["s102-eth0"]}')))
    info(GLOBALS.net['s102'].cmd(shared.get_ovs_add_flow_cmd('s102', f'in_port={GLOBALS.switch_interface_port_mapping["s102"]["s102-eth3"]},priority=499,dl_type=0x806,nw_proto=1,actions=output:{GLOBALS.switch_interface_port_mapping["s102"]["s102-eth0"]}')))
    info(GLOBALS.net['s102'].cmd(shared.get_ovs_add_flow_cmd('s102', f'in_port={GLOBALS.switch_interface_port_mapping["s102"]["s102-eth101"]},priority=499,dl_type=0x806,nw_proto=1,actions=output:{GLOBALS.switch_interface_port_mapping["s102"]["s102-eth0"]}')))
    info(GLOBALS.net['s102'].cmd(shared.get_ovs_add_flow_cmd('s102', f'in_port={GLOBALS.switch_interface_port_mapping["s102"]["s102-eth103"]},priority=499,dl_type=0x806,nw_proto=1,actions=output:{GLOBALS.switch_interface_port_mapping["s102"]["s102-eth0"]}')))
    info(GLOBALS.net['s102'].cmd(shared.get_ovs_add_flow_cmd('s102', f'in_port={GLOBALS.switch_interface_port_mapping["s102"]["s102-eth104"]},priority=499,dl_type=0x806,nw_proto=1,actions=output:{GLOBALS.switch_interface_port_mapping["s102"]["s102-eth0"]}')))
    info(GLOBALS.net['s102'].cmd(shared.get_ovs_add_flow_cmd('s102', f'priority=0,dl_type=0x806,nw_proto=1,actions=flood')))
    # s103
    info(GLOBALS.net['s103'].cmd(shared.get_ovs_add_flow_cmd('s103', f'in_port={GLOBALS.switch_interface_port_mapping["s103"]["s103-eth0"]},priority=499,dl_type=0x806,nw_proto=1,actions=output:{GLOBALS.switch_interface_port_mapping["s103"]["s103-eth4"]}')))
    info(GLOBALS.net['s103'].cmd(shared.get_ovs_add_flow_cmd('s103', f'in_port={GLOBALS.switch_interface_port_mapping["s103"]["s103-eth4"]},priority=499,dl_type=0x806,nw_proto=1,actions=output:{GLOBALS.switch_interface_port_mapping["s103"]["s103-eth0"]}')))
    info(GLOBALS.net['s103'].cmd(shared.get_ovs_add_flow_cmd('s103', f'in_port={GLOBALS.switch_interface_port_mapping["s103"]["s103-eth101"]},priority=499,dl_type=0x806,nw_proto=1,actions=output:{GLOBALS.switch_interface_port_mapping["s103"]["s103-eth0"]}')))
    info(GLOBALS.net['s103'].cmd(shared.get_ovs_add_flow_cmd('s103', f'in_port={GLOBALS.switch_interface_port_mapping["s103"]["s103-eth102"]},priority=499,dl_type=0x806,nw_proto=1,actions=output:{GLOBALS.switch_interface_port_mapping["s103"]["s103-eth0"]}')))
    info(GLOBALS.net['s103'].cmd(shared.get_ovs_add_flow_cmd('s103', f'in_port={GLOBALS.switch_interface_port_mapping["s103"]["s103-eth104"]},priority=499,dl_type=0x806,nw_proto=1,actions=output:{GLOBALS.switch_interface_port_mapping["s103"]["s103-eth0"]}')))
    info(GLOBALS.net['s103'].cmd(shared.get_ovs_add_flow_cmd('s103', f'priority=0,dl_type=0x806,nw_proto=1,actions=flood')))
    # s104
    info(GLOBALS.net['s104'].cmd(shared.get_ovs_add_flow_cmd('s104', f'in_port={GLOBALS.switch_interface_port_mapping["s104"]["s104-eth0"]},priority=499,dl_type=0x806,nw_proto=1,actions=output:{GLOBALS.switch_interface_port_mapping["s104"]["s104-eth5"]},output:{GLOBALS.switch_interface_port_mapping["s104"]["s104-eth6"]}')))
    info(GLOBALS.net['s104'].cmd(shared.get_ovs_add_flow_cmd('s104', f'in_port={GLOBALS.switch_interface_port_mapping["s104"]["s104-eth5"]},priority=499,dl_type=0x806,nw_proto=1,actions=output:{GLOBALS.switch_interface_port_mapping["s104"]["s104-eth0"]}')))
    info(GLOBALS.net['s104'].cmd(shared.get_ovs_add_flow_cmd('s104', f'in_port={GLOBALS.switch_interface_port_mapping["s104"]["s104-eth6"]},priority=499,dl_type=0x806,nw_proto=1,actions=output:{GLOBALS.switch_interface_port_mapping["s104"]["s104-eth0"]}')))
    info(GLOBALS.net['s104'].cmd(shared.get_ovs_add_flow_cmd('s104', f'in_port={GLOBALS.switch_interface_port_mapping["s104"]["s104-eth101"]},priority=499,dl_type=0x806,nw_proto=1,actions=output:{GLOBALS.switch_interface_port_mapping["s104"]["s104-eth0"]}')))
    info(GLOBALS.net['s104'].cmd(shared.get_ovs_add_flow_cmd('s104', f'in_port={GLOBALS.switch_interface_port_mapping["s104"]["s104-eth102"]},priority=499,dl_type=0x806,nw_proto=1,actions=output:{GLOBALS.switch_interface_port_mapping["s104"]["s104-eth0"]}')))
    info(GLOBALS.net['s104'].cmd(shared.get_ovs_add_flow_cmd('s104', f'in_port={GLOBALS.switch_interface_port_mapping["s104"]["s104-eth103"]},priority=499,dl_type=0x806,nw_proto=1,actions=output:{GLOBALS.switch_interface_port_mapping["s104"]["s104-eth0"]}')))
    info(GLOBALS.net['s104'].cmd(shared.get_ovs_add_flow_cmd('s104', f'priority=0,dl_type=0x806,nw_proto=1,actions=flood')))

    # Router switches
    info(GLOBALS.net['s1'].cmd(shared.get_ovs_add_flow_cmd('s1', f'priority=499,dl_type=0x806,nw_proto=1,actions=flood')))
    info(GLOBALS.net['s2'].cmd(shared.get_ovs_add_flow_cmd('s2', f'priority=499,dl_type=0x806,nw_proto=1,actions=flood')))
    info(GLOBALS.net['s3'].cmd(shared.get_ovs_add_flow_cmd('s3', f'priority=499,dl_type=0x806,nw_proto=1,actions=flood')))
    info(GLOBALS.net['s4'].cmd(shared.get_ovs_add_flow_cmd('s4', f'priority=499,dl_type=0x806,nw_proto=1,actions=flood')))
    info(GLOBALS.net['s5'].cmd(shared.get_ovs_add_flow_cmd('s5', f'priority=499,dl_type=0x806,nw_proto=1,actions=flood')))
    info(GLOBALS.net['s6'].cmd(shared.get_ovs_add_flow_cmd('s6', f'priority=499,dl_type=0x806,nw_proto=1,actions=flood')))

    s0_switch = 's0'

    # s0 to 8.8.8.8
    cmd_s0_internet = shared.get_ovs_flow_rule_with_dst_ip("8.8.8.8", GLOBALS.switch_interface_port_mapping[s0_switch]["s0-eth6"])
    info(GLOBALS.net[s0_switch].cmd(shared.get_ovs_add_flow_cmd(s0_switch, f'{cmd_s0_internet}')))

    # s0 to hs
    cmd_s0_hs = shared.get_ovs_flow_rule_with_dst_mac(GLOBALS.network_spec['hosts']['hs']['mac'], GLOBALS.switch_interface_port_mapping[s0_switch]["s0-eth0"])
    info(GLOBALS.net[s0_switch].cmd(shared.get_ovs_add_flow_cmd(s0_switch, f'{cmd_s0_hs}')))

    for host in GLOBALS.client_hosts_list:
        controlled_switch = GLOBALS.network_spec['hosts'][host]['default_path_switch']
        s0_to_controlled_switch_src_interface = shared.get_interface_name(s0_switch, controlled_switch)

        # S0 -> controlled switch
        s0_to_controlled_switch_cmd = shared.get_ovs_flow_rule_with_dst_mac(GLOBALS.network_spec['hosts'][host]['mac'], GLOBALS.switch_interface_port_mapping[s0_switch][s0_to_controlled_switch_src_interface])
        info(GLOBALS.net[s0_switch].cmd(shared.get_ovs_add_flow_cmd(s0_switch, f'{s0_to_controlled_switch_cmd}')))

    for host in GLOBALS.client_hosts_list:
        router_switch = GLOBALS.network_spec['hosts'][host]['router_switch']
        controlled_switch = GLOBALS.network_spec['hosts'][host]['default_path_switch']

        router_switch_to_host_src_side_interface = GLOBALS.network_spec['hosts'][host]['dst_int']
        router_switch_to_controlled_switch_src_side_interface = shared.get_interface_name(router_switch, controlled_switch)

        # router switch --> 8.8.8.8 controlled switch
        router_to_nat_cmd = shared.get_ovs_flow_rule_with_in_port_and_dst_ip(GLOBALS.switch_interface_port_mapping[router_switch][router_switch_to_host_src_side_interface], '8.8.8.8', GLOBALS.switch_interface_port_mapping[router_switch][router_switch_to_controlled_switch_src_side_interface])
        info(GLOBALS.net[router_switch].cmd(shared.get_ovs_add_flow_cmd(router_switch, f'{router_to_nat_cmd}')))

        # router switch --> hs controlled switch
        router_to_hs_cmd = shared.get_ovs_flow_rule_with_in_port_and_dst_mac(GLOBALS.switch_interface_port_mapping[router_switch][router_switch_to_host_src_side_interface], GLOBALS.network_spec['hosts']['hs']['mac'], GLOBALS.switch_interface_port_mapping[router_switch][router_switch_to_controlled_switch_src_side_interface])
        info(GLOBALS.net[router_switch].cmd(shared.get_ovs_add_flow_cmd(router_switch, f'{router_to_hs_cmd}')))

        # router switch -> host
        router_to_host_cmd = shared.get_ovs_flow_rule_with_dst_mac(GLOBALS.network_spec['hosts'][host]['mac'], GLOBALS.switch_interface_port_mapping[router_switch][router_switch_to_host_src_side_interface])
        info(GLOBALS.net[router_switch].cmd(shared.get_ovs_add_flow_cmd(router_switch, f'{router_to_host_cmd}')))

        controlled_switch_to_router_switch_src_side_interface = shared.get_interface_name(controlled_switch, router_switch)
        controlled_switch_to_s0_switch_src_side_interface = shared.get_interface_name(controlled_switch, 's0')

        # controlled switch -> 8.8.8.8 (passing through s0)
        forward_cmd_internet = shared.get_ovs_flow_rule_with_dst_ip('8.8.8.8', GLOBALS.switch_interface_port_mapping[controlled_switch][controlled_switch_to_s0_switch_src_side_interface])
        info(GLOBALS.net[controlled_switch].cmd(shared.get_ovs_add_flow_cmd(controlled_switch, f'{forward_cmd_internet}')))

        # controlled switch -> server (passing through s0)
        forward_cmd_server = shared.get_ovs_flow_rule_with_src_mac_and_dst_mac(GLOBALS.network_spec['hosts'][host]['mac'], GLOBALS.network_spec['hosts']['hs']['mac'], GLOBALS.switch_interface_port_mapping[controlled_switch][controlled_switch_to_s0_switch_src_side_interface])
        info(GLOBALS.net[controlled_switch].cmd(shared.get_ovs_add_flow_cmd(controlled_switch, f'{forward_cmd_server}')))

        # controlled switch -> router switch
        backward_cmd = shared.get_ovs_flow_rule_with_dst_mac(GLOBALS.network_spec['hosts'][host]['mac'], GLOBALS.switch_interface_port_mapping[controlled_switch][controlled_switch_to_router_switch_src_side_interface])
        info(GLOBALS.net[controlled_switch].cmd(shared.get_ovs_add_flow_cmd(controlled_switch, f'{backward_cmd}')))

    info( "*** Running CLI\n" )
    GLOBALS.cli = CLI( GLOBALS.net )

    info( "*** Stopping network\n" )
    GLOBALS.net.stop()