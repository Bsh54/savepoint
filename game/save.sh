#!/bin/sh
# Flush the world to disk before a capture, so the point's disk is clean.
rcon-cli save-all flush
