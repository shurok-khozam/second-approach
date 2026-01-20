import os
from mininet.log import info


class GlobalsHolder:
    def __init__(self, config):
        self.net = None
        self.cli = None
        self.max_host_bw = 3.1
        self.max_switch_bw = 9.1
        self.max_server_bw = (self.max_host_bw - 0.1) * 3 + 0.1
        self.network_spec = {}
        self.network_dir = os.path.dirname(os.path.abspath(__file__))

        self.tcp_flows = {}
        self.tcp_flow_directory = f'{self.network_dir}/tcp'
        self.tcp_flow_server_file = f'{self.tcp_flow_directory}/TcpServer.py'
        self.tcp_flow_client_file = f'{self.tcp_flow_directory}/TcpClient.py'
        self.tcp_receivers = []

        self.ddos_flooding_attacks = {}
        self.ditg_flows = {}
        self.ditg_directory = '/home/mininet-user/D-ITG-2.8.1-r1023-src/D-ITG-2.8.1-r1023/bin'
        self.ditg_receivers = []
        self.mhddos_start_path = '/home/mininet-user/MHDDoS/start.py'
        self.tmp_dir = os.path.dirname(os.path.abspath(__file__)) + "/../reinforcement/tmp"
        self.servers = ['hs']
        if not (config['servers'] is None or config['servers'] == '' or config['servers'] == '[]'):
            self.servers = config['servers'].lstrip("[").rstrip("]").split(',')
        self.attackers = []
        if not (config['attackers'] is None or config['attackers'] == '' or config['attackers'] == '[]'):
            self.attackers = config['attackers'].lstrip("[").rstrip("]").split(',')
        self.manual_receivers = config['manuel_receivers']
        self.controlled_switches_list = []
        self.router_switches_list = []
        self.client_hosts_list = []
        self.switch_interface_port_mapping = {}
        self.unified_host_bandwidth = None
        if not (config['unified_host_bandwidth'] is None or config['unified_host_bandwidth'] == ''):
            self.unified_host_bandwidth = float(config['unified_host_bandwidth'])
        self.unified_switch_bandwidth = None
        if not (config['unified_switch_bandwidth'] is None or config['unified_switch_bandwidth'] == ''):
            self.unified_switch_bandwidth = float(config['unified_switch_bandwidth'])
def init(config):
    global GLOBALS
    GLOBALS = GlobalsHolder(config)
    print("--> init called")

def get_host_switch_turn_on_link_command(host_ip, connected_switch, switch_port):
    return f'ovs-ofctl add-flow {connected_switch} ip,priority=2,nw_dst={host_ip},actions=output:{switch_port}'

def get_host_switch_turn_off_link_command(host_ip, connected_switch):
    return f'ovs-ofctl --strict del-flows {connected_switch} ip,priority=2,nw_dst={host_ip}'

def get_current_connected_switch_from_switch_dict(src_switch):
    global GLOBALS
    for dst_switch in GLOBALS.network_spec['switches'][src_switch]['connections'].keys():
        if GLOBALS.network_spec['switches'][src_switch]['connections'][dst_switch]['connected']:
            return dst_switch

def turn_down_link(src_switch, src_int, dst_switch, dst_int):
    info(f"*** Deactivate link {src_switch}({src_int}) --> {dst_switch}({dst_int})  ***\n")
    info(GLOBALS.net[src_switch].cmd(f'ifconfig {src_int} down'))
    info(GLOBALS.net[dst_switch].cmd(f'ifconfig {dst_int} down'))

def turn_up_link(src_switch, src_int, dst_switch, dst_int):
    info(f"*** Activate link {src_switch}({src_int}) --> {dst_switch}({dst_int})  ***\n")
    info(GLOBALS.net[src_switch].cmd(f'ifconfig {src_int} up'))
    info(GLOBALS.net[dst_switch].cmd(f'ifconfig {dst_int} up'))

def get_interface_name(src, dst):
    return f'{src}-eth{dst.lstrip("s")}'

def get_ovs_flow_rule_with_src_ip_and_dst_ip(ip_src, ip_dst, output_port):
    return f'ip,priority=500,nw_src={ip_src},nw_dst={ip_dst},actions=output:{output_port}'

def get_ovs_flow_rule_with_src_mac(mac_src, output_port):
    return f'priority=500,dl_src={mac_src},actions=output:{output_port}'

def get_ovs_flow_rule_with_in_port_and_src_mac(in_port, mac_src, output_port):
    return f'priority=500,in_port={in_port},dl_src={mac_src},actions=output:{output_port}'

def get_ovs_flow_rule_with_src_ip(ip_src, output_port):
    return f'ip,priority=500,nw_src={ip_src},actions=output:{output_port}'

def get_ovs_flow_rule_with_in_port_and_src_ip(in_port,ip_src, output_port):
    return f'ip,in_port={in_port},priority=65535,nw_src={ip_src},actions=output:{output_port}'

def get_ovs_flow_rule_with_in_port_and_dst_ip(in_port, ip_dst, output_port):
    return f'ip,in_port={in_port},priority=65535,nw_dst={ip_dst},actions=output:{output_port}'

def get_ovs_flow_rule_with_in_port_and_dst_mac(in_port, mac_dst, output_port):
    return f'in_port={in_port},priority=65535,dl_dst={mac_dst},actions=output:{output_port}'

def get_ovs_flow_rule_with_in_port(in_port, output_port):
    return f'in_port={in_port},priority=65535,actions=output:{output_port}'

def get_ovs_flow_rule_with_dst_ip(ip_dst, output_port):
    return f'ip,priority=65535,nw_dst={ip_dst},actions=output:{output_port}'
def get_ovs_flow_rule_with_dst_mac(mac_dst, output_port):
    return f'priority=65535,dl_dst={mac_dst},actions=output:{output_port}'
def get_ovs_flow_rule_with_src_mac_and_dst_mac(mac_src, mac_dst, output_port):
    return f'priority=65535,dl_src={mac_src},dl_dst={mac_dst},actions=output:{output_port}'

def get_ovs_del_flow_rule_with_dst_mac(mac_dst):
    return f'dl_dst={mac_dst}'

def get_ovs_del_flow_rule_with_src_mac_and_dst_mac(mac_src, mac_dst):
    return f'dl_src={mac_src},dl_dst={mac_dst}'

def get_ovs_add_flow_cmd(switch, cmd):
    info(f'{switch} ==> ovs-ofctl add-flow {cmd}\n')
    return f'ovs-ofctl add-flow {switch} {cmd}'
def get_ovs_del_flow_cmd(switch, cmd):
    info(f'{switch} ==> ovs-ofctl del-flows {cmd}\n')
    return f'ovs-ofctl del-flows {switch} {cmd}'

def get_host_status(host_name):
    global GLOBALS
    return GLOBALS.network_spec['hosts'][host_name]