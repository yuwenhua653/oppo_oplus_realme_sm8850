/* SPDX-License-Identifier: GPL-2.0-only */
/* Standalone Linux arm64 PID 1. No radios, modules or external transport. */
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned long word;
struct addr { u16 family, pad; u32 node, port; };
struct packet { u32 cmd, service, instance, node, port; };
struct pollfd { int fd; short events, revents; };
struct timespec { long sec, nsec; };
_Static_assert(sizeof(struct addr) == 12 && sizeof(struct packet) == 20, "QRTR UAPI");
enum {
    CLOSE=57, WRITE=64, PPOLL=73, REBOOT=142, SOCKET=198, BIND=200,
    GETSOCKNAME=204, SENDTO=206, RECVFROM=207, OPENAT=56,
    AF_QIPCRTR=42, SOCK_DGRAM=2, SOCK_NONBLOCK=04000, POLLIN=1,
    QRTR_NEW_SERVER=4, QRTR_NEW_LOOKUP=10, QRTR_DEL_LOOKUP=11
};
#define CTRL 0xfffffffeu
#define SERVICE_BASE 0x66000000u
static long sys(word n, word a, word b, word c, word d, word e, word f)
{
    register word x0 asm("x0")=a, x1 asm("x1")=b, x2 asm("x2")=c, x3 asm("x3")=d;
    register word x4 asm("x4")=e, x5 asm("x5")=f, x8 asm("x8")=n;
    asm volatile("svc 0" : "+r"(x0) : "r"(x1),"r"(x2),"r"(x3),"r"(x4),
                 "r"(x5),"r"(x8) : "memory","cc");
    return (long)x0;
}
static long uart;
static void say(const char *s)
{
    word n=0;
    while(s[n]) ++n;
    sys(WRITE,uart,(word)s,n,0,0,0);
}
static void number(long num)
{
    char buf[24], *p=buf+sizeof(buf);
    *--p=0;
    word v=num<0 ? -(word)num : (word)num;
    do { *--p='0'+v%10; v/=10; } while(v);
    if(num<0) *--p='-';
    say(p);
}
__attribute__((noreturn)) static void stop(void)
{
    sys(REBOOT,0xfee1dead,0x28121969,0x4321fedc,0,0,0);
    for(;;) asm volatile("wfe");
}
static void require(int valid, const char *item, long code)
{
    if(valid) return;
    say("QRTEST FAIL "); say(item); say(" result="); number(code); say("\n");
    stop();
}
static long client(struct addr *ns)
{
    long fd=sys(SOCKET,AF_QIPCRTR,SOCK_DGRAM|SOCK_NONBLOCK,0,0,0,0);
    require(fd>=0,"socket",fd);
    struct addr sq={AF_QIPCRTR,0,1,0};
    u32 len=sizeof(sq);
    long ret=sys(BIND,fd,(word)&sq,len,0,0,0);
    require(!ret,"autobind",ret);
    ret=sys(GETSOCKNAME,fd,(word)&sq,(word)&len,0,0,0);
    require(!ret && len==sizeof(sq) && sq.family==AF_QIPCRTR && sq.node==1 &&
            sq.port && sq.port!=CTRL,"getsockname",ret);
    ns->family=AF_QIPCRTR;
    ns->pad=0;
    ns->node=sq.node;
    ns->port=CTRL;
    return fd;
}
static int lookup(long fd, const struct addr *ns, u32 cmd, u32 service)
{
    struct packet req={cmd,service,0,0,0}, reply;
    long ret=sys(SENDTO,fd,(word)&req,sizeof(req),0,(word)ns,sizeof(*ns));
    require(ret==sizeof(req),"sendto",ret);
    if(cmd==QRTR_DEL_LOOKUP) return 0; /* delete has no completion notice */
    struct pollfd ev={(int)fd,POLLIN,0};
    struct timespec limit={1,0};
    ret=sys(PPOLL,(word)&ev,1,(word)&limit,0,0,0);
    if(!ret) return 0;
    require(ret==1 && ev.revents==POLLIN,"ppoll",ret<0 ? ret : ev.revents);
    struct addr from;
    u32 len=sizeof(from);
    /* MSG_TRUNC returns full payload length, including any excess bytes. */
    ret=sys(RECVFROM,fd,(word)&reply,sizeof(reply),0x20,(word)&from,(word)&len);
    require(ret==sizeof(reply),"recvfrom",ret);
    require(len==sizeof(from) && from.family==AF_QIPCRTR && from.node==ns->node &&
            from.port==CTRL,"reply source",from.port);
    require(reply.cmd==QRTR_NEW_SERVER && !reply.service && !reply.instance &&
            !reply.node && !reply.port,"expected empty NEW_SERVER",reply.cmd);
    return 1;
}
void _start(void)
{
    uart=sys(OPENAT,-100,(word)"/dev/ttyAMA0",1,0,0,0);
    if(uart<0) uart=1;
    say("QRTEST begin AF_QIPCRTR local-only\n");
    long limit=0;
    for(unsigned pass=1;pass<=2;++pass) {
        struct addr ns;
        long fd=client(&ns);
        unsigned slot;
        for(slot=1;slot<=129;++slot) {
            if(!lookup(fd,&ns,QRTR_NEW_LOOKUP,SERVICE_BASE+slot)) break;
            if(slot==64 || slot==65 || slot==128) {
                say("QRTEST end-notice received slot="); number(slot); say("\n");
            }
        }
        say("QRTEST round="); number(pass); say(" empty="); number(slot-1);
        say(" first_missing="); number(slot); say("\n");
        require(slot==65 || slot==129,"unexpected boundary",slot);
        if(!limit) limit=slot-1;
        require(slot-1==limit,"capacity after socket release",slot-1);
        if(pass==1) {
            /* One deletion on the existing socket must restore one slot. */
            lookup(fd,&ns,QRTR_DEL_LOOKUP,SERVICE_BASE+1);
            require(lookup(fd,&ns,QRTR_NEW_LOOKUP,SERVICE_BASE+slot),
                    "retry after delete",slot);
            say("QRTEST delete-one and retry PASS\n");
        }
        long ret=sys(CLOSE,fd,0,0,0,0,0);
        require(!ret,"close",ret);
    }
    say("QRTEST release and refill PASS limit="); number(limit); say("\n");
    stop();
}
