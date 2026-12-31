#!/usr/bin/env python3
"""Run from a patched modules checkout. Builds just the real GPIO resolver."""
import pathlib,subprocess,sys,tempfile
module='qcom/opensource/camera-kernel/drivers/cam_sensor_module/cam_res_mgr/cam_res_mgr.c'
base=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '.')
source=(base/module).read_text()
start=source.index('static int cam_res_mgr_myron_tele_gpios(')
end=source.index('static int cam_res_mgr_parse_dt_shared_pinctrl_gpio(', start)
helper=source[start:end]
assert 'return cam_res_mgr_myron_tele_gpios(dt);' in source[end:source.index('static int cam_res_mgr_parse_dt(struct device *dev)',end)]
pre=r"""
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef uint32_t u32;
#define EPROBE_DEFER 517
#define U16_MAX UINT16_MAX
#define IS_ENABLED(a) (a)
#define ARRAY_SIZE(a) (sizeof(a)/sizeof((a)[0]))
#define CAM_INFO(id,fmt,a,b) do { (void)sizeof(fmt); ++logged; } while (0)
struct cam_res_mgr_dt {int num_shared_pctrl_gpio;unsigned shared_pctrl_gpio[2];const char *pctrl_name[2];int myron_pinctrl_mclk;};
struct device_node {const char *compat; int refs,available;} nodes[4];
struct of_phandle_args {struct device_node *np; int args_count; u32 args[2];};
static int CONFIG_TARGET_PRODUCT_MYRON,logged,cci,slot,master,reset,ncells,missing,reads;
static const char *soc;
static struct cam_res_mgr_dt dt;
static int gpio[2],bad_parse;
static struct of_phandle_args pins[2];
static int of_machine_is_compatible(const char *s){return !strcmp(s,soc);}
static struct device_node *get(int i){if(i==missing)return NULL; ++nodes[i].refs;return &nodes[i];}
static struct device_node *of_find_node_by_path(const char*s){
 if(!strcmp(s,"/soc/qcom,cci0@941b000/qcom,cam-sensor3"))return get(0);
 assert(!strcmp(s,"/soc/pinctrl@f000000"));return get(2);
}
static struct device_node *of_get_parent(struct device_node*n){assert(n==nodes);return get(1);}
static int of_device_is_available(struct device_node*n){return n->available;}
static int of_device_is_compatible(struct device_node*n,const char*s){return !strcmp(n->compat,s);}
static int of_property_read_u32(struct device_node*n,const char*k,u32*v){
 if(!strcmp(k,"cell-index"))*v=n==nodes?slot:cci;
 else if(!strcmp(k,"cci-master"))*v=master;
 else if(!strcmp(k,"gpio-reset"))*v=reset;
 else return -ENOENT;
 return 0;
}
static int of_property_count_u32_elems(struct device_node*n,const char*k){assert(n==nodes&&!strcmp(k,"gpios"));return ncells;}
static int of_parse_phandle_with_args(struct device_node*n,const char*k,const char*c,int i,struct of_phandle_args*a){
 assert(n==nodes&&!strcmp(k,"gpios")&&!strcmp(c,"#gpio-cells")&&i>=0&&i<2);
 if(i==bad_parse)return -EINVAL;
 *a=pins[i]; ++a->np->refs; return 0;
}
static void of_node_put(struct device_node*n){if(n)assert(--n->refs>=0);}
static int of_get_named_gpio(struct device_node*n,const char*k,int i){assert(n==nodes&&!strcmp(k,"gpios"));++reads;return gpio[i];}
"""
post=r"""
static int cases;
static void fixture(void){
 dt=(struct cam_res_mgr_dt){2,{604,617},{"cam_tele","cam_tele"},0};
 soc="qcom,canoe";CONFIG_TARGET_PRODUCT_MYRON=1;logged=reads=0;
 nodes[0]=(struct device_node){"qcom,cam-sensor",0,1};
 nodes[1]=(struct device_node){"qcom,cci",0,1};
 nodes[2]=(struct device_node){"qcom,canoe-tlmm",0,1};
 pins[0]=(struct of_phandle_args){&nodes[2],2,{92,0}};
 pins[1]=(struct of_phandle_args){&nodes[2],2,{105,0}};
 missing=bad_parse=-1;cci=master=0;slot=3;reset=1;ncells=6;
 gpio[0]=732;gpio[1]=745;
}
static void check(int expect,int changed){
 unsigned a=dt.shared_pctrl_gpio[0],b=dt.shared_pctrl_gpio[1];
 assert(cam_res_mgr_myron_tele_gpios(&dt)==expect);
 assert(dt.shared_pctrl_gpio[0]==(changed?(unsigned)gpio[0]:a));
 assert(dt.shared_pctrl_gpio[1]==(changed?(unsigned)gpio[1]:b));
 assert(dt.myron_pinctrl_mclk==changed);
 assert(logged==changed);
 if(!changed&&!expect)assert(!reads);
 for(unsigned i=0;i<ARRAY_SIZE(nodes);i++)assert(!nodes[i].refs);
 ++cases;
}
#define TEST(change,rc) do {fixture();change;check(rc,0);}while(0)
int main(void){
 fixture();check(0,1);
 fixture();soc="qcom,canoep";gpio[0]=604;gpio[1]=617;check(0,1);
 TEST(CONFIG_TARGET_PRODUCT_MYRON=0,0);TEST(soc="qcom,other",0);
 TEST(dt.num_shared_pctrl_gpio=1,0); TEST(dt.shared_pctrl_gpio[1]=616,0);
 TEST(dt.pctrl_name[0]="other",0);
 TEST(cci=1,-EINVAL);TEST(slot=0,-EINVAL);TEST(master=1,-EINVAL);
 TEST(reset=0,-EINVAL);TEST(ncells=5,-EINVAL);TEST(ncells=9,-EINVAL);
 TEST(gpio[1]++,-EINVAL);TEST(gpio[0]=91,-EINVAL);TEST(gpio[1]=65536,-EINVAL);
 for(int i=0;i<3;i++){
  TEST(nodes[i].available=0,-EINVAL); TEST(nodes[i].compat="other",-EINVAL);
  TEST(missing=i,-EINVAL);
 }
 for(int i=0;i<2;i++){
  TEST(bad_parse=i,-EINVAL); TEST(pins[i].args_count=1,-EINVAL);
  TEST(pins[i].args[0]++,-EINVAL);TEST(pins[i].args[1]=1,-EINVAL);
  TEST(pins[i].np=&nodes[3],-EINVAL);
  TEST(gpio[i]=-EPROBE_DEFER,-EPROBE_DEFER);TEST(gpio[i]=-ENODEV,-EINVAL);
 }
 printf("PASS %d Myron tele GPIO cases, no leaked OF references\n",cases);
}
"""
with tempfile.TemporaryDirectory(dir='.') as d:
    exe=pathlib.Path(d)/'test'
    subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-O2','-fsanitize=undefined','-fno-sanitize-recover=all','-x','c','-','-o',str(exe)],input=pre+helper+post,text=True,check=True)
    subprocess.run([str(exe.resolve())],check=True)
