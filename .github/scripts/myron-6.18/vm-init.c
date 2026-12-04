/* SPDX-License-Identifier: GPL-2.0-only */
/* Standalone ARM64 PID 1 for the myron EROFS and signed-module test. */
typedef __UINTPTR_TYPE__ word;
static long call(long n, word a, word b, word c, word d, word e)
{
	register word x0 __asm__("x0") = a, x1 __asm__("x1") = b, x2 __asm__("x2") = c;
	register word x3 __asm__("x3") = d, x4 __asm__("x4") = e, x8 __asm__("x8") = n;
	__asm__ volatile ("svc 0" : "+r"(x0) : "r"(x1), "r"(x2), "r"(x3), "r"(x4), "r"(x8) : "memory", "cc");
	return (long)x0;
}

static long uart;
static void say(const char *s)
{
	word len = 0;
	while (s[len]) len++;
	call(64, uart, (word)s, len, 0, 0);
}
static long op(const char *p, unsigned int flags)
{
	return call(56, -100, (word)p, flags, 0, 0);
}
static void closefd(long fd) { call(57, fd, 0, 0, 0, 0); }
static void stop(void)
{
	call(142, 0xfee1dead, 0x28121969, 0x4321fedc, 0, 0);
	for (;;) __asm__ volatile ("wfe");
}
static void require(long result, const char *what)
{
	if (result >= 0) return;
	say("MYRON_TEST_FAILED "); say(what); say(" errno=");
	char digits[24]; unsigned pos = sizeof(digits) - 1;
	digits[pos] = 0; unsigned long n = -result;
	do { digits[--pos] = '0' + n % 10; n /= 10; } while (n);
	say(digits + pos); say("\n"); stop();
}

void _start(void)
{
	static char path[150] = "/vendor_dlkm/lib/modules/";
	char list[1280];
	unsigned prefix = sizeof("/vendor_dlkm/lib/modules/") - 1;
	long image, loop, manifest, n;
	uart = op("/dev/ttyAMA0", 1);
	require(call(40, (word)"sysfs", (word)"/sys", (word)"sysfs", 0, 0), "sysfs");
	long enforce = op("/sys/module/module/parameters/sig_enforce", 0);
	char flag;
	require(enforce, "signature policy");
	if (call(63, enforce, (word)&flag, 1, 0, 0) != 1 || (flag != 'Y' && flag != '1'))
		require(-22, "module signature enforcement");
	closefd(enforce);
	image = op("/module-image", 0); require(image, "Image open");
	loop = op("/dev/loop0", 2); require(loop, "loop open");
	require(call(29, loop, 0x4c00 /* LOOP_SET_FD */, image, 0, 0), "attach EROFS");
	require(call(40, (word)"/dev/loop0", (word)"/vendor_dlkm", (word)"erofs", 1, 0), "mount EROFS");
	manifest = op("/vendor_dlkm/lib/modules/modules.load", 0); require(manifest, "modules.load");
	n = call(63, manifest, (word)list, sizeof(list), 0, 0); require(n, "read manifest");
	if (!n || n == sizeof(list) || list[n-1] != '\n') require(-22, "manifest length");
	for (long i=0; i<n;) {
		unsigned j = prefix;
		for (; i<n && list[i]!='\n'; ++i) {
			char c=list[i];
			if (j >= sizeof(path)-4 || !((c>='a' && c<='z') || (c>='0' && c<='9') || c=='_' || c=='-'))
				require(-22, "module name");
			path[j++] = c;
		}
		++i; path[j++]='.'; path[j++]='k'; path[j++]='o'; path[j]=0;
		long fd=op(path,0); require(fd,path);
		require(call(273, fd, (word)"", 0, 0, 0),path); closefd(fd);
		say("MYRON_MODULE_LOADED "); say(path); say("\n");
	}
	closefd(manifest);
	require(op("/sys/module/socinfo", 0), "socinfo registered");
	require(op("/sys/block/zram0", 0), "zram0 registered");
	say("MYRON_V14_SIGNED_DLKM_OK\n");
	stop();
}
