/* Executes the untouched standalone 12.2 BEEp_Noise3 routine via Rosetta.
   Dispatcher test: only the two host-context boundaries in a private copy are
   redirected; all coordinate, octave and noise arithmetic remains untouched. */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <errno.h>
#include <math.h>
#include <mach-o/loader.h>
typedef int (*noise_fn)(double*,double*);
extern void wiggle_block(void *entry, unsigned prop, double seed, int tnum, unsigned tden, double freq, double amp, double oct, double mult, double *out);
extern void dispatcher_return(void);
int main(int argc,char **argv) {
 if(argc!=2){fprintf(stderr,"usage: runner BEE.dylib\n");return 2;}
 FILE *f=fopen(argv[1],"rb"); if(!f){perror("fopen");return 3;}
 struct mach_header_64 h; fread(&h,sizeof h,1,f);
 if(h.magic!=MH_MAGIC_64 || h.cputype!=CPU_TYPE_X86_64){return 4;}
 size_t cap=0x640000; unsigned char *base=mmap(NULL,cap,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANON,-1,0);
 if(base==MAP_FAILED){perror("mmap");return 5;}
 for(unsigned i=0;i<h.ncmds;i++){
   long pos=ftell(f); struct load_command lc; fread(&lc,sizeof lc,1,f);
   if(lc.cmd==LC_SEGMENT_64){struct segment_command_64 s;fseek(f,pos,SEEK_SET);fread(&s,sizeof s,1,f);
     if(!strcmp(s.segname,"__TEXT")||!strcmp(s.segname,"__DATA")){
       if(s.vmaddr+s.vmsize>cap)return 6;
       fseek(f,s.fileoff,SEEK_SET);if(fread(base+s.vmaddr,1,s.filesize,f)!=s.filesize)return 7;
     }
   } fseek(f,pos+lc.cmdsize,SEEK_SET);
 }
 fclose(f);
 /* redirect the original context-resolving call to a stub reading the
    independently injected property ID from the synthetic frame. */
 unsigned char stub[]={0x8b,0x85,0xf8,0xfb,0xff,0xff,0xc3}; // mov -0x408(%rbp),%eax; ret
 memcpy(base+0xcebe0,stub,sizeof stub);
 // dispatcher continuation is not numerical: redirect to wrapper restoration.
 unsigned char exitstub[12]={0x48,0xb8}; uint64_t ret=(uint64_t)(uintptr_t)&dispatcher_return;
 memcpy(exitstub+2,&ret,8);exitstub[10]=0xff;exitstub[11]=0xe0;
 memcpy(base+0xec008,exitstub,sizeof exitstub);
 if(mprotect(base,0x53f000,PROT_READ|PROT_EXEC)){perror("mprotect");return 8;}
 noise_fn fn=(noise_fn)(base+0xcf0b0);
 char mode;
 while(scanf(" %c",&mode)==1){
   if(mode=='n'){double v[3],o;if(scanf("%lf%lf%lf",v,v+1,v+2)!=3)return 9;fn(v,&o);printf("%.17g\n",o);}
   else if(mode=='w'){unsigned p,d;int n;double s,fr,a,oc,m,o[3];if(scanf("%u%lf%d%u%lf%lf%lf%lf",&p,&s,&n,&d,&fr,&a,&oc,&m)!=8)return 10; wiggle_block(base+0xebe23,p,s,n,d,fr,a,oc,m,o);printf("%.17g %.17g %.17g\n",o[0],o[1],o[2]);}
   else if(mode=='t'){double v[]={0,0,0},o;fn(v,&o);for(int j=0;j<8194;j++){int p;double g[3];memcpy(&p,base+0x5ead80+4*j,4);memcpy(g,base+0x5f2d90+24*j,24);printf("%d %.17g %.17g %.17g\n",p,g[0],g[1],g[2]);}}
   else return 11;
 }
 return 0;
}
