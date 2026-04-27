from migen import *
from litex.gen import *

from litepcie.common import *
from litepcie.phy.common import PHYTXDatapath, PHYRXDatapath

def reverse_bytes_32b(signal):
    return Cat(*(signal[i - 8:i] for i in range(32, 0, -8)))

class ECP5PCIePHY(LiteXModule):
    def __init__(self, platform, cd = 'sys'):
        #self.endianness = 'little'
        self.endianness = 'big'
        self.data_width = 32
        self.bar0_mask = get_bar_mask(0x100000)
        self.max_payload_size = 128
        self.max_request_size = 128

        self.id = Signal(16)

        self.sink   = stream.Endpoint(phy_layout(self.data_width))
        self.source = stream.Endpoint(phy_layout(self.data_width))
        self.msi    = stream.Endpoint(msi_layout())

        self.cd_pcie = ClockDomain()

        leds = Signal(8)
        for i in range(8):
            self.comb += platform.request('user_led', i).eq(~leds[i])

        self.comb += platform.request('refclk_en').eq(1)
        pads = platform.request('pcie_x1')

        self.rx_datapath = PHYRXDatapath(core_data_width = self.data_width, pcie_data_width = 32, clock_domain = cd)
        self.tx_datapath = PHYTXDatapath(core_data_width = self.data_width, pcie_data_width = 32, clock_domain = cd)

        self.comb += [
            self.sink.connect(self.tx_datapath.sink),
            self.rx_datapath.source.connect(self.source),

            self.rx_datapath.sink.be.eq(0xf),
        ]

        self.specials += Instance('ecp5_pcie',
            o_clk = self.cd_pcie.clk,

            i_refclk_p = pads.clk_p,
            i_refclk_n = pads.clk_n,
            i_rx_p = pads.rx_p,
            i_rx_n = pads.rx_n,
            o_tx_p = pads.tx_p,
            o_tx_n = pads.tx_n,

            i_o_ready = self.rx_datapath.sink.ready,
            o_o_valid = self.rx_datapath.sink.valid,
            o_o_data  = reverse_bytes_32b(self.rx_datapath.sink.dat),
            o_o_last  = self.rx_datapath.sink.last,

            o_i_ready = self.tx_datapath.source.ready,
            i_i_valid = self.tx_datapath.source.valid,
            i_i_data  = reverse_bytes_32b(self.tx_datapath.source.dat),
            i_i_last  = self.tx_datapath.source.last,

            o_debug_leds = leds,
        )

        platform.add_source('ecp5_pcie.v')
