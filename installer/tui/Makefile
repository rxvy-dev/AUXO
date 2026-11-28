# auxo-tui: the Auxo GNU/Linux text installer
CC ?= cc
CFLAGS ?= -O2 -pipe
CFLAGS += -Wall -Wextra -std=c11
LDLIBS = -lncursesw

auxo-tui: auxo-tui.c axo_pixel.h
	$(CC) $(CFLAGS) -o $@ auxo-tui.c $(LDFLAGS) $(LDLIBS)

clean:
	rm -f auxo-tui
.PHONY: clean
