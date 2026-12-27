/* MIT. Keep the application as the responsible Cocoa process, including AX. */
#include <mach-o/dyld.h>
#include <stdlib.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <limits.h>
#include <dlfcn.h>
#include <wchar.h>
#include <sys/stat.h>

int main(int argc, char **argv) {
    char image[PATH_MAX], base[PATH_MAX], home[PATH_MAX], lib[PATH_MAX], app[PATH_MAX];
    uint32_t n=sizeof image;
    umask(0077);
    if (_NSGetExecutablePath(image,&n) || !realpath(image,base)) return 71;
    for(int i=0;i<2;i++) {
        char *end=strrchr(base,'/');
        if (!end) return 72;
        *end=0;
    }
#ifdef __aarch64__
    const char *cpu="arm64";
#else
    const char *cpu="x86_64";
#endif
    if (snprintf(home,sizeof home,"%s/Resources/%s",base,cpu)>=(int)sizeof home ||
        snprintf(lib,sizeof lib,"%s/lib/libpython3.12.dylib",home)>=(int)sizeof lib ||
        snprintf(app,sizeof app,"%s/Resources/mac_window.py",base)>=(int)sizeof app) return 73;
    void *python=dlopen(lib,RTLD_NOW|RTLD_GLOBAL);
    if (!python) { fprintf(stderr,"%s\n",dlerror()); return 74; }
    wchar_t *(*decode)(const char *,size_t *)=dlsym(python,"Py_DecodeLocale");
    void (*sethome)(const wchar_t *)=dlsym(python,"Py_SetPythonHome");
    int (*run)(int,char **)=dlsym(python,"Py_BytesMain");
    if (!decode || !sethome || !run) return 75;
    wchar_t *prefix=decode(home,NULL);
    if (!prefix) return 76;
    sethome(prefix);
    char *args[]={base,"-I","-S","-B","-X","utf8",app,NULL,NULL};
    if (argc==2 && (!strcmp(argv[1],"--self-test") || !strcmp(argv[1],"--secondary-test"))) args[7]=argv[1];
    return run(args[7]?8:7,args);
}
