"""Extract and fault inject r7 open, ioctl and import. No device or firmware."""
from pathlib import Path
import re,subprocess,os,tempfile
src=Path(__file__).resolve().parent
ev=src.parent/'modules/qcom/opensource/eva-kernel/msm/eva'
def fn(f,n):
    return re.search(r'^static [^\n;{}]*?\b'+n+r'\([^;{]*?\)\s*\{.*?^\}',(ev/f).read_text(),re.M|re.S).group()+'\n'
test=r"""
#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <stdbool.h>
typedef uint32_t u32; typedef uint64_t u64, dma_addr_t;
struct inode { int tag; }; struct file {void *private_data;};
struct msm_cvp_inst { struct { int resources; } *core; };
static struct msm_cvp_inst instance;
static bool fail_open,fail_alloc;
static int fail_in, fail_out, ret, allocated, unpins, calls, pin_errno, map_errno;
static struct msm_cvp_inst *msm_cvp_open(int type, int t) {return fail_open?NULL:&instance;}
#define current 1
#define MSM_CVP_USER 0
#define dprintk(...) ((void)0)
#define dprintk_rl(...) ((void)0)
static char msg[96];
#define pr_warn_ratelimited(...) ((void)snprintf(msg,sizeof(msg),__VA_ARGS__))
#define pr_info_ratelimited pr_warn_ratelimited
enum {SESSION_CREATE=1, SESSION_START, EVA_KMD_SESSION_CONTROL,
 EVA_KMD_REGISTER_BUFFER, EVA_KMD_SET_SYS_PROPERTY,EVA_KMD_GET_SYS_PROPERTY,
 EVA_KMD_UPDATE_POWER,EVA_KMD_SEND_CMD_PKT,EVA_KMD_SEND_FENCE_CMD_PKT,EVA_KMD_RECEIVE_MSG_PKT};
struct eva_kmd_arg {u32 type; union {
 struct {u32 ctrl_type;} session_ctrl;
 struct {u32 index;} regbuf;
 u64 hfi_pkt[4];
} data;};
struct cvp_hfi_cmd_session_hdr {struct {
 u32 session_id, stream_idx, packet_type; struct { u64 transaction_id;} client_data;
} header; };
#define CVP_PERF 1
#define msm_cvp_debug 0
#define GFP_KERNEL 0
#define get_aon_time() (0)
#define get_pkt_name_from_type(t) ("")
static void *kzalloc(size_t size, int flag) {if(fail_alloc)return NULL; allocated++; return calloc(1,size);}
static void kfree(void *ptr) { allocated--;free(ptr); }
static int convert_from_user(struct eva_kmd_arg *dst, unsigned long a, struct msm_cvp_inst *inst) {
 *dst=*(struct eva_kmd_arg *)a;return fail_in;
}
static int convert_to_user(struct eva_kmd_arg *dst,unsigned long a) { return fail_out; }
static int msm_cvp_private(void *inst,unsigned int cmd, struct eva_kmd_arg *arg) { calls++;return ret; }
struct dma_buf {size_t size;};
struct msm_cvp_smem {struct dma_buf *dma_buf;u32 flags,mapping_info,pkt_type,device_addr,size;void *kvaddr;};
struct cvp_dma_buf_vmap {void *vaddr;};
#define SZ_4K 4096
#define SMEM_SECURE 1
#define DMA_BIDIRECTIONAL 0
#define min_t(t,a,b) ((a)<(b)?(a):(b))
static struct {bool checksum_enabled;} cvp_hfi_defs[1];
static int cvp_pin_buffer_flags(struct dma_buf *b, u32 *f) {return pin_errno;}
static void cvp_unpin_buffer(struct dma_buf *b) {++unpins;}
static int msm_dma_get_device_address(struct dma_buf *b,u32 align,dma_addr_t *iova,u32 flags,void *res,void *map) {
 *iova=0x1000; return map_errno;
}
static int get_pkt_index_from_type(u32 pkt){return 0;}
static int dma_buf_begin_cpu_access(struct dma_buf *b,int d) {abort();}
static int dma_buf_end_cpu_access(struct dma_buf *b,int d) {abort();}
static int msm_cvp_dma_buf_vmap(struct dma_buf *b, struct cvp_dma_buf_vmap *v){abort();}
"""
test+=fn('cvp.c','cvp_open')+fn('msm_cvp_ioctl.c','cvp_ioctl_stage')+fn('msm_cvp_ioctl.c','cvp_ioctl')+fn('cvp_smem.c','msm_cvp_map_smem_helper')
test+=r'''
static void check(const char *label, int rc) {
 char want[96];snprintf(want,sizeof(want),"msm_cvp: av stage=%s rc=%d\n",label,rc);
 assert(!strcmp(want,msg));assert(allocated==0);msg[0]=0;
}
int main(void) {
 struct file f={0}; fail_open=true;
 assert(cvp_open(NULL,&f)==-ENOMEM&&!f.private_data);check("open",-ENOMEM);
 fail_open=false;assert(!cvp_open(NULL,&f)&&f.private_data==&instance);check("open",0);
 struct eva_kmd_arg req={.type=EVA_KMD_SESSION_CONTROL,.data.session_ctrl.ctrl_type=SESSION_CREATE};
 #define CALL() cvp_ioctl(&instance,0,(unsigned long)&req)
 fail_alloc=true;assert(CALL()==-ENOMEM);check("ioctl_alloc",-ENOMEM);fail_alloc=false;
 fail_in=-EFAULT;assert(CALL()==-EFAULT&&calls==0);check("copy_in",-EFAULT);fail_in=0;
 fail_out=-EFAULT;assert(CALL()==-EFAULT&&calls==1);check("copy_out",-EFAULT);fail_out=0;
 assert(!CALL());check("create",0);
 ret=-EINVAL;assert(CALL()==ret);check("create",ret);
 req.data.session_ctrl.ctrl_type=SESSION_START;assert(CALL()==ret);check("start",ret);
 ret=0;assert(!CALL());check("start",0);ret=-EIO;
 req.data.session_ctrl.ctrl_type=UINT32_MAX;assert(CALL()==ret);check("control",ret);
 req.type=EVA_KMD_REGISTER_BUFFER;req.data.regbuf.index=1;assert(CALL()==ret);check("register_dsp",ret);
 req.data.regbuf.index=0;assert(CALL()==ret);check("register_wncc",ret);
 const char *labels[]={"set_property","get_property","power","send","fence","receive","ioctl"};
 for(u32 i=0;i<7;i++) {req.type=EVA_KMD_SET_SYS_PROPERTY+i;assert(CALL()==ret);check(labels[i],ret);}
 ret=0;assert(!CALL()&&!msg[0]&&!allocated);
 struct dma_buf b={4096};struct msm_cvp_smem s={.dma_buf=&b};
 instance.core=calloc(1,sizeof(*instance.core));
 pin_errno=-EXDEV;assert(msm_cvp_map_smem_helper(&s,&instance)==-EXDEV&&!unpins);check("pin",-EXDEV);
 pin_errno=0;map_errno=-ERANGE;assert(msm_cvp_map_smem_helper(&s,&instance)==-ERANGE&&unpins==1);check("map",-ERANGE);
 map_errno=0;assert(!msm_cvp_map_smem_helper(&s,&instance)&&unpins==2&&!msg[0]&&s.device_addr==4096);
 free(instance.core);puts("PASS open, ioctl, import pin and mapping stage labels/errno/unpin semantics");
}
'''
with tempfile.TemporaryDirectory() as tmp:
    c=Path(tmp)/'trace.c';c.write_text(test)
    exe=c.with_suffix('')
    subprocess.run([os.environ.get('CC','cc'),'-std=gnu11','-Wall','-Wextra','-Werror','-Wformat-security','-Wno-unused-parameter','-Wno-unused-but-set-variable','-fsanitize=undefined','-fno-sanitize-recover=all',c,'-o',exe],check=True)
    subprocess.run([exe],check=True)
