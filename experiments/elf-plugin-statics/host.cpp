#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <dlfcn.h>
#include <link.h>
#include "cells.hpp"

static constexpr int limit = 64;
static Word host_cells[3] = {};
static unsigned lookups = 0;
extern "C" Word *resolve(unsigned key) {
    ++lookups;
    return key < 3 ? &host_cells[key] : nullptr;
}
static void check(bool ok, const char* msg) {
    if (!ok) {
        const char* d = dlerror();
        std::fprintf(stderr, "%s%s%s\n", msg, d ? ": " : "", d ? d : "");
        std::exit(2);
    }
}
static bool eq(const char *a, const char *b) { return !std::strcmp(a,b); }
template<class T> static T symbol(void *h, const char *name) {
    void *p = dlsym(h, name);
    check(p != nullptr, name);
    return reinterpret_cast<T>(p);
}

static Lmid_t lmid(void *handle) {
    Lmid_t id = -1;
    check(dlinfo(handle, RTLD_DI_LMID, &id) == 0, "dlinfo");
    return id;
}
struct Module {
    void *h;
    Word *(*addr)(unsigned);
    Word (*next)(unsigned);
    Lmid_t ns;
    void open(unsigned id, Lmid_t which, bool global, bool host) {
        char file[64];
        std::snprintf(file, sizeof(file), "./p%02u.so", id);
        int flags = RTLD_NOW | (global ? RTLD_GLOBAL : RTLD_LOCAL);
        h = which == LM_ID_BASE ? dlopen(file, flags) : dlmopen(which, file, flags);
        check(h != nullptr, file);
        ns = lmid(h);
        check(symbol<unsigned(*)()>(h,"plugin_id")() == id, "plugin ID mismatch");
        if (host) check(symbol<int(*)(Resolve)>(h,"bind_slots")(resolve) == 1, "binding");
        addr = symbol<Word*(*)(unsigned)>(h,"cell_address");
        next = symbol<Word(*)(unsigned)>(h,"increment");
    }
    void close() {
        check(dlclose(h)==0, "dlclose");
        h = nullptr; next = nullptr; addr = nullptr;
    }
};
static void matrix(const char *mode, int n, bool host) {
    check(n >= 2 && n <= limit, "bad n");
    Module m[limit]{};
    bool reverse = eq(mode,"reverse");
    bool separate = eq(mode,"isolated");
    bool together = eq(mode,"group");
    int nspaces=0;
    for (int j=0; j<n; ++j) {
        Lmid_t requested = separate ? LM_ID_NEWLM :
            (together ? (j ? m[0].ns : LM_ID_NEWLM) : LM_ID_BASE);
        m[j].open(reverse ? n-1-j : j, requested, eq(mode,"global"), host);
        bool fresh=true;
        for (int i=0; i<j; ++i) {
            check(m[i].h!=m[j].h, "one handle used twice");
            if (m[i].ns==m[j].ns) fresh=false;
        }
        nspaces+=fresh;
        if (separate || together) check(m[j].ns!=LM_ID_BASE, "expected new namespace");
        else check(m[j].ns==LM_ID_BASE, "expected base namespace");
    }
    check(nspaces==(separate?n:1), "namespace count");
    const unsigned before=lookups;
    check(before==(host?3u*unsigned(n):0u), "setup lookups");
    Word *seen[3][limit]{};
    int distinct[3]{};
    for (int j=0; j<n; ++j) {
        for (unsigned k=0; k<3; ++k) {
            Word *p=m[j].addr(k);
            check(p!=nullptr && (!host || p==&host_cells[k]), "bad target");
            int prev=0;
            for (int i=0; i<j; ++i) prev+=(p==seen[k][i]);
            for (unsigned other=0; other<3; ++other) if (other!=k) {
                for (int i=0; i<=j; ++i) check(p!=seen[other][i],"distinct keys alias");
            }
            seen[k][j]=p;
            distinct[k]+=(prev==0);
            Word old=m[j].next(k);
            check(old==Word(prev) && *p==old+1, "increments disagree with addresses");
            if (k==0) std::printf("%s%llu", j?",":"values=", (unsigned long long)old);
        }
    }
    check(lookups==before, "resolver called during access");
    check(distinct[0]==distinct[1] && distinct[1]==distinct[2],"inconsistent key results");
    std::printf(" images=%d namespaces=%d extra=%d cells=%d setup=%u hot=%u\n",
       n,nspaces,(separate||together)?nspaces:0,distinct[0],before,lookups-before);
    for (int j=n-1; j>=0; --j) m[j].close();
}
static void reload(bool host) {
    Module a{};
    a.open(0, LM_ID_BASE,false,host);
    check(a.next(0)==0, "wrong initial value");
    a.close();
    void *still = dlopen("./p00.so", RTLD_NOW|RTLD_NOLOAD|RTLD_LOCAL);
    bool resident=still!=nullptr;
    if(still) check(dlclose(still)==0, "dlclose NOLOAD");
    else dlerror();
    a.open(0, LM_ID_BASE,false,host);
    Word old=a.next(0);
    std::printf("resident=%d values=0,%llu\n", int(resident), (unsigned long long)old);
    a.close();
}
// A successful dlclose need not release the last object in its namespace.
static void reuse() {
    Lmid_t ids[limit]{};
    int distinct = 0;
    for (int i=0; i<limit; ++i) {
        void *h = dlmopen(LM_ID_NEWLM, "./p00.so", RTLD_NOW | RTLD_LOCAL);
        if (!h) {
            const char *why=dlerror();
            check(i>0 && why && std::strstr(why, "no more namespaces"),
                  why ? why : "unexpected namespace error");
            std::printf("completed=%d distinct=%d exhausted=1\n", i, distinct);
            return;
        }
        auto id = lmid(h);
        check(id!=LM_ID_BASE, "expected a new namespace");
        int j = 0;
        while (j<distinct && ids[j]!=id) ++j;
        if (j==distinct) ids[distinct++] = id;
        auto next = symbol<Word(*)(unsigned)>(h,"increment");
        check(next(0)==0 && next(0)==1, "unexpected fresh counter");
        check(dlclose(h)==0, "dlclose");
    }
    std::printf("completed=%d distinct=%d exhausted=0\n", limit, distinct);
}
// Hold each distinct namespace open while probing the budget. The parent
// releases both children only after both reported their live counts.
static void capacity(int host_plugins) {
    void *h[limit]{};
    Lmid_t ids[limit]{};
    int n=0;
    char why[1024]="probe limit reached";
    const char *probe = host_plugins ? "./probe.so" : "./p00.so";
    for (; n<limit; ++n) {
        h[n]=dlmopen(LM_ID_NEWLM, probe, RTLD_NOW|RTLD_LOCAL);
        if (!h[n]) {
            const char *msg=dlerror();
            std::snprintf(why,sizeof why,"%s",msg?msg:"dlmopen error");
            break;
        }
        ids[n]=lmid(h[n]);
        check(ids[n]!=LM_ID_BASE, "base namespace");
        for (int i=0; i<n; ++i) check(ids[n]!=ids[i], "namespace repeated");
    }
    void *base = dlopen("./p00.so", RTLD_NOW|RTLD_LOCAL);
    check(base && lmid(base)==LM_ID_BASE,"base dlopen failed");
    std::printf("extra=%d base_dlopen=ok reason=%s\n",n,why);
    std::fflush(stdout);
    if (host_plugins) {
        check(n > 0, "could not create any namespace");
        // Keep every namespace live while registering ordinary plugins.
        matrix("local", host_plugins, true);
    } else {
        int input = std::getchar();
        check(input=='x',"parent synchronization failed");
    }
    check(dlclose(base)==0,"base close");
    while(n) check(dlclose(h[--n])==0,"isolated close");
}
int main(int argc, char **argv) {
    check(argc==4, "usage: host MODE N host|direct");
    bool host = eq(argv[3],"host");
    if (eq(argv[1],"capacity")) capacity(host ? std::atoi(argv[2]) : 0);
    else if (eq(argv[1],"reuse")) reuse();
    else if (eq(argv[1],"reload")) reload(host);
    else matrix(argv[1], std::atoi(argv[2]),host);
}
