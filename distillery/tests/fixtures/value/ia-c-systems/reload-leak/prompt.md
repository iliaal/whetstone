Our daemon calls store_load() again on every SIGHUP and runs out of file descriptors after a few weeks. It also crashed once in store_close() after a failed reload. Fix store.c.
