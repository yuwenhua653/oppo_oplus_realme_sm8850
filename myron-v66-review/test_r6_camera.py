#!/usr/bin/env python3
"""Exercise the real pinmux checks and the camera shared GPIO lifetime together."""
import pathlib
import subprocess
import sys
import tempfile


def fixture(modules, kernel):
    src = (modules / 'qcom/opensource/camera-kernel/drivers/cam_sensor_module/'
           'cam_res_mgr/cam_res_mgr.c').read_text()
    mux = (kernel / 'drivers/pinctrl/pinmux.c').read_text()
    assert 'dt->myron_pinctrl_mclk = true;' in src
    assert 'IS_ERR_OR_NULL(cam_res->pctrl_res[i].suspend)' in src

    def fn(text, start):
        i = text.index(start)
        return text[i:text.index('\n}', i) + 2] + '\n'

    return (PRE + fn(mux, 'static int pin_request(') +
            fn(mux, 'static const char *pin_free(') + MODEL +
            ''.join(fn(src, signature) for signature in [
                'int cam_res_mgr_util_get_idx_from_shared_pctrl_gpio(',
                'static bool cam_res_mgr_gpio_is_in_shared_pctrl_gpio(',
                'static bool cam_res_mgr_gpio_is_in_shared_gpio(',
                'static int cam_res_mgr_shared_pinctrl_select_state(',
                'static int cam_res_mgr_add_device(',
                'static struct cam_gpio_res *cam_res_mgr_find_if_gpio_in_list(',
                'static bool cam_res_mgr_myron_mclk(',
                'static void cam_res_mgr_drop_gpio(',
                'int cam_res_mgr_gpio_request(',
                'static void cam_res_mgr_gpio_free(',
                'int cam_res_mgr_gpio_set_value(',
            ]) + TEST)


PRE = r"""
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned int uint;
#define GPIOF_IN 1
#define scoped_guard(t,lock) if (1)
#define dev_dbg(...) ((void)0)
#define dev_err(...) ((void)0)
#define dev_err_probe(...) ((void)0)
#define try_module_get(x) true
#define module_put(x) ((void)0)
#define WARN_ON(x) (x)
struct pinctrl_gpio_range { int id; };
struct pinctrl_setting_mux { int func; };
struct pin_desc {
    const char *name, *mux_owner, *gpio_owner;
    int mux_usecount;
    const struct pinctrl_setting_mux *mux_setting;
};
struct pinctrl_dev;
struct pinmux_ops {
    bool strict;
    bool (*function_is_gpio)(struct pinctrl_dev *, unsigned);
    int (*gpio_request_enable)(struct pinctrl_dev *, struct pinctrl_gpio_range *, unsigned);
    int (*request)(struct pinctrl_dev *, unsigned);
    void (*free)(struct pinctrl_dev *, unsigned);
    void (*gpio_disable_free)(struct pinctrl_dev *, struct pinctrl_gpio_range *, unsigned);
};
struct pinctrl_desc { struct pinmux_ops *pmxops; };
struct pinctrl_dev { struct pinctrl_desc *desc; };
static struct pin_desc pins[2];
#define pin_desc_get(p,idx) (&pins[idx])
"""
MODEL = r"""
enum { MCLK = 604, RESET = 617 };
static bool is_gpio(struct pinctrl_dev *p, unsigned f) { (void)p; return !f; }
static struct pinmux_ops ops = { .strict = true, .function_is_gpio = is_gpio };
static struct pinctrl_desc pdesc = { &ops };
static struct pinctrl_dev ctl = { &pdesc };
static struct pinctrl_gpio_range range;
static struct pinctrl_setting_mux muxes[] = { {1}, {0} };
enum { PINCTRL_STATUS_GOT, PINCTRL_STATUS_ACTIVE, PINCTRL_STATUS_SUSPEND, PINCTRL_STATUS_PUT };
static int state, fail_state, requests[2], frees[2], level;
static void release_mux(void)
{
    if (!state) return;
    for (int i=0; i<2; ++i) {
        assert(pins[i].mux_usecount == 1);
        assert(pin_free(&ctl, i, NULL));
    }
    state = 0;
}
static int pinctrl_select_state(int handle, int next)
{
    (void)handle;
    if (next == state) return 0;
    if (fail_state == next) return -EIO;
    release_mux();
    for (int i=0; i<2; ++i) {
        assert(!pin_request(&ctl, i, "cam-res-mgr", NULL));
        pins[i].mux_setting = &muxes[i];
    }
    state = next;
    return 0;
}
static int gpio_request_one(uint gpio, unsigned long flags, const char *label)
{
    (void)label;
    int i = gpio == RESET;
    assert(gpio == MCLK || i);
    assert(!pins[i].gpio_owner && flags == (unsigned)!i);
    int rc = pin_request(&ctl, i, "tlmm:gpio", &range);
    if (!rc) requests[i]++;
    return rc;
}
static void gpio_free(uint gpio)
{
    int i = gpio == RESET;
    assert(pin_free(&ctl, i, &range));
    frees[i]++;
}
static void gpio_set_value_cansleep(uint gpio, int value)
{
    assert(gpio == RESET && pins[1].gpio_owner);
    level = value;
}
#define CAM_DBG(...) ((void)0)
#define CAM_ERR(...) ((void)0)
#define mutex_lock(ptr) do { assert(!*(ptr)); *(ptr) = 1; } while(0)
#define mutex_unlock(ptr) do { assert(*(ptr)); *(ptr) = 0; } while(0)
struct list_head { struct list_head *next, *prev; };
static void INIT_LIST_HEAD(struct list_head *n) { n->next = n->prev = n; }
static bool list_empty(struct list_head *n) { return n->next == n; }
static void list_add_tail(struct list_head *n, struct list_head *h) {
    n->next = h; n->prev = h->prev; h->prev->next = n; h->prev = n;
}
static void list_del_init(struct list_head *n) {
    n->prev->next = n->next; n->next->prev = n->prev; INIT_LIST_HEAD(n);
}
#define get_entry(node, v, member) ((__typeof__(v))((char *)(node)-offsetof(__typeof__(*(v)),member)))
#define list_for_each_entry(v,h,m) \
    for (struct list_head *n_=(h)->next; n_!=(h) && ((v)=get_entry(n_,v,m)); n_=n_->next)
#define list_for_each_entry_safe(v,tmp,h,m) \
    for (struct list_head *n_=(h)->next, *next_; n_!=(h) && (next_=n_->next, \
          (tmp)=NULL, (void)(tmp), (v)=get_entry(n_,v,m)); n_=next_)
struct device { int id; };
struct cam_dev_res { struct list_head list; struct device *dev; };
struct cam_gpio_res { struct list_head list, dev_list; uint gpio; int power_on_count; };
struct cam_res_mgr_dt {
    int num_shared_pctrl_gpio, num_shared_gpio;
    uint shared_pctrl_gpio[2], shared_gpio[2];
    bool myron_pinctrl_mclk;
};
struct cam_pinctrl_res { int active, suspend, pstatus; };
static struct {
    int shared_gpio_enabled, gpio_res_lock, pinctrl;
    struct cam_res_mgr_dt dt;
    struct cam_pinctrl_res pctrl_res[2];
    struct list_head gpio_res_list;
} mgr, *cam_res = &mgr;
static int fail_alloc, outstanding;
static void *allocate(size_t size)
{
    if (fail_alloc && --fail_alloc == 0) return NULL;
    void *p = calloc(1, size);
    assert(p);
    ++outstanding;
    return p;
}
#define CAM_MEM_ZALLOC(n,f) allocate(n)
#define CAM_MEM_FREE(p) do { assert(p); free(p); --outstanding; (p)=NULL; } while(0)
"""
TEST = r"""
static struct device sensor, eeprom, motor;
static int take(struct device *dev)
{
    int rc = cam_res_mgr_gpio_request(dev, MCLK, GPIOF_IN, "CAMIF_MCLK3");
    if (rc) return rc;
    rc = cam_res_mgr_gpio_request(dev, RESET, 0, "CAM_RESET1_1P8");
    if (rc) cam_res_mgr_gpio_free(dev, MCLK);
    return rc;
}
static void drop(struct device *dev)
{
    cam_res_mgr_gpio_free(dev, RESET);
    cam_res_mgr_gpio_free(dev, MCLK);
}
static void idle(void)
{
    assert(!mgr.gpio_res_lock && list_empty(&mgr.gpio_res_list) && !outstanding);
    for (int i=0;i<2;i++) assert(!pins[i].gpio_owner && requests[i] == frees[i]);
}
int main(void)
{
    INIT_LIST_HEAD(&mgr.gpio_res_list);
    mgr.shared_gpio_enabled = 1;
    mgr.dt.num_shared_pctrl_gpio = 2;
    mgr.dt.shared_pctrl_gpio[0] = MCLK;
    mgr.dt.shared_pctrl_gpio[1] = RESET;
    for (int i=0;i<2;i++) {
        mgr.pctrl_res[i].active = PINCTRL_STATUS_ACTIVE;
        mgr.pctrl_res[i].suspend = PINCTRL_STATUS_SUSPEND;
    }
    /* The legacy table works on 6.12. The same second request fails with strict pinmux. */
    ops.strict = false;
    assert(!take(&sensor)); drop(&sensor); idle();
    assert(!take(&motor)); drop(&motor); idle();
    release_mux();
    ops.strict = true;
    assert(!take(&eeprom)); drop(&eeprom); idle();
    assert(state == PINCTRL_STATUS_SUSPEND && pins[0].mux_setting->func);
    assert(take(&sensor) == -EINVAL); idle();
    int legacy_mclk = requests[0];
    mgr.dt.myron_pinctrl_mclk = true;
    assert(cam_res_mgr_gpio_request(&sensor, MCLK, 0, "wrong") == -EINVAL); idle();
    fail_state = PINCTRL_STATUS_ACTIVE;
    assert(take(&sensor) == -EIO); idle();
    assert(mgr.pctrl_res[0].pstatus == PINCTRL_STATUS_SUSPEND);
    fail_state = 0;
    for (int i=1;i<=4;i++) {
        fail_alloc=i;
        assert(take(&sensor) == -ENOMEM);
        idle();
    }
    for (int cycle=0;cycle<64;cycle++) {
        assert(!take(&eeprom));
        assert(!take(&sensor));
        assert(!take(&sensor)); /* repeated client must not duplicate dev_list */
        assert(outstanding == 6);
        fail_alloc = 2;
        assert(take(&motor) == -ENOMEM && outstanding == 6);
        assert(state == PINCTRL_STATUS_ACTIVE && pins[1].gpio_owner);
        assert(!take(&motor) && outstanding == 8);
        assert(cam_res_mgr_gpio_set_value(MCLK,1) == -EINVAL);
        assert(!cam_res_mgr_gpio_set_value(RESET,1) && level);
        assert(!cam_res_mgr_gpio_set_value(RESET,1) && level);
        assert(!cam_res_mgr_gpio_set_value(RESET,0) && level);
        drop(&eeprom); drop(&sensor);
        assert(state == PINCTRL_STATUS_ACTIVE && pins[1].gpio_owner && outstanding == 4);
        assert(!cam_res_mgr_gpio_set_value(RESET,0) && !level);
        drop(&motor); idle();
        assert(state == PINCTRL_STATUS_SUSPEND);
    }
    assert(!take(&sensor));
    fail_state = PINCTRL_STATUS_SUSPEND;
    drop(&sensor); idle();
    assert(mgr.pctrl_res[0].pstatus == PINCTRL_STATUS_ACTIVE);
    assert(mgr.pctrl_res[1].pstatus == PINCTRL_STATUS_ACTIVE);
    fail_state = 0;
    assert(!take(&sensor)); drop(&sensor); idle();
    assert(state == PINCTRL_STATUS_SUSPEND && requests[0] == legacy_mclk);
    release_mux();
    puts("PASS strict pinmux conflict reproduced, 64 shared cycles, failures and retry");
    return 0;
}
"""
if __name__ == '__main__':
    source = fixture(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))
    with tempfile.TemporaryDirectory() as d:
        exe = pathlib.Path(d)/'r6-tele'
        subprocess.run(['cc','-std=gnu11','-O2','-Wall','-Wextra','-Werror',
                        '-fsanitize=undefined','-fno-sanitize-recover=all',
                        '-x','c','-','-o',str(exe)], input=source, text=True, check=True)
        subprocess.run([str(exe)],check=True)
