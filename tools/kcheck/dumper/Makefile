# kcheck dumper — read-only kdata capture for 14.22.
#
# DUMP_HOST IS DELIBERATELY REQUIRED, with no default. A default here would be the address of
# whoever wrote it, and a payload that silently sends a kernel dump to the wrong machine is a
# worse failure than one that will not build. The console lane sets it to an address the CONSOLE
# can reach, which is not necessarily the one this Mac uses.
#
#   make DUMP_HOST=<addr> DUMP_PORT=<port>
#
ifdef PS5_PAYLOAD_SDK
    include $(PS5_PAYLOAD_SDK)/toolchain/prospero.mk
else
    $(error PS5_PAYLOAD_SDK is undefined)
endif

ifndef DUMP_HOST
    $(error DUMP_HOST is undefined: set the address the CONSOLE should send the dump to)
endif
DUMP_PORT ?= 9030

ELF := kcheck_dumper.elf

CFLAGS := -Wall -Werror -g -DDUMP_HOST='"$(DUMP_HOST)"' -DDUMP_PORT=$(DUMP_PORT)

all: $(ELF)

$(ELF): main.c reads_1422.h
	$(CC) $(CFLAGS) -o $@ main.c

reads_1422.h:
	$(error reads_1422.h is missing: python3 -m tools.kcheck.kcheck --emit-reads <14_22.h> > $@)

clean:
	rm -f $(ELF)
