`timescale 1ns/1ps
`include "isa.vh"
// POLICY 0=A, 1=B, 2=C. W must be a power of two from 4 to 32.
// NINT 1, 2 or 4 integer ALUs. Issue width is two, so a third or fourth ALU can
// never receive an operation in the same cycle and only two are instantiated.
// Circular ROB slots double as the issue window. A/B use architectural
// names in the forwarding file. C uses physical names and a free-tag FIFO.
module superscalar #(parameter POLICY=2, W=8, NINT=2)
 (input clk,rst,input [31:0] inst0,inst1,mem_in,
  output reg [7:0] fetch,output [7:0] raddr,waddr,output we,output [31:0] wdata,
  output reg halted);
  localparam C=(POLICY==2), MASK=W-1;
  reg [31:0] regs[0:31],prf[0:63];
  reg [5:0] rat[0:31],pool[0:W-1];
  reg [63:0] ready;
  reg [31:0] ins[0:W-1],result[0:W-1];
  reg [7:0] pc[0:W-1],address[0:W-1],destpc[0:W-1];
  reg [5:0] srca[0:W-1],srcb[0:W-1],dst[0:W-1],old[0:W-1];
  reg [2:0] left[0:W-1];
  reg [W-1:0] issued,done,taken;
  reg [5:0] head,tail,count,free_rd,free_wr;
  reg [31:0] d0,d1;
  reg [7:0] base;
  reg valid,blocked,stopping;
  wire raw_i,war_i,waw_i;
  pair_check hazards(d0,d1,raw_i,war_i,waw_i);
  wire [4:0] op0=d0[31:27],op1=d1[31:27],rd0=d0[26:22],rd1=d1[26:22];
  function control;
    input [4:0] op;
    begin control=(op>=`BEQ && op<=`JMP) || op==`BLE || op==`BLT; end
  endfunction
  // A control instruction ends a group. Keep a predicted sequential pair
  // in Decode, but do not allocate past unresolved control or HALT.
  wire single=control(op0) || op0==`HALT;
  wire put0=valid && !blocked && !stopping && count<=(single?W-1:W-2);
  wire put1=put0 && !single;
  wire raw=put1 && raw_i,war=put1 && war_i,waw=put1 && waw_i;
  wire [5:0] h1=(head+1)&MASK,t1=(tail+1)&MASK;
  wire ret0=count!=0 && done[head];
  wire ret1=ret0 && count>1 && done[h1] &&
    !(ins[head][31:27]==`STORE && ins[h1][31:27]==`STORE);
  wire [31:0] ri0=ins[head],ri1=ins[h1],rv0=result[head],rv1=result[h1];
  wire [7:0] rp0=pc[head],rp1=pc[h1];
  wire store0=ret0 && ri0[31:27]==`STORE;
  assign we=store0 || (ret1 && ri1[31:27]==`STORE);
  assign waddr=store0?address[head]:address[h1];
  assign wdata=store0?rv0:rv1;
  wire alloc0=put0 && rd0!=0,alloc1=put1 && rd1!=0;
  wire release0=ret0 && ri0[26:22]!=0,release1=ret1 && ri1[26:22]!=0;
  wire [5:0] new0=C?pool[free_rd]:{1'b0,rd0};
  wire [5:0] new1=C?pool[(free_rd+alloc0)&MASK]:{1'b0,rd1};

  // Completion arbitration. Two result ports, oldest eligible first.
  // A closes the gate at the first incomplete older operation.
  integer j,q,c0,c1;
  reg finish0,finish1,gate;
  always @* begin
    finish0=0; finish1=0; c0=0; c1=0; gate=1;
    for(j=0;j<W;j=j+1) begin
      q=(head+j)&MASK;
      if(j<count && !done[q]) begin
        if(gate && issued[q] && left[q]==1) begin
          if(!finish0) begin finish0=1; c0=q; end
          else if(!finish1) begin finish1=1; c1=q; end
        end else if(POLICY==0) gate=0;
      end
    end
  end
  wire [7:0] fp0=pc[c0],fp1=pc[c1];
  wire br0=finish0 && control(ins[c0][31:27]);
  wire br1=finish1 && control(ins[c1][31:27]);
  wire redirect=(br0 && taken[c0]) || (br1 && taken[c1]);
  wire [7:0] correct=br0?destpc[c0]:destpc[c1];

  // Oldest-first wakeup/select. pending includes earlier unissued writes
  // and this cycle's first selection. In A/B, capturing reads at issue
  // eliminates WAR. WAW waits for completion. C tracks RAW by tag only.
  integer k,s,i0,i1,nint;
  reg issue0,issue1,stop_scan,used_fp,used_ls,mem_fence;
  reg [31:0] pending,unread;
  // Both result buses bypass the file in the cycle they broadcast.
  wire [5:0] ftag0=finish0?dst[c0]:0,ftag1=finish1?dst[c1]:0;
  wire [63:0] awake=ready | (64'b1<<ftag0) | (64'b1<<ftag1);
  reg [4:0] op,rd;
  reg [2:0] kind,unit0,unit1;
  reg data_wait,resource_wait,any_data,any_resource;
  always @* begin
    issue0=0; issue1=0; i0=0; i1=0; unit0=0; unit1=0;
    stop_scan=0; used_fp=0; used_ls=0; nint=0; mem_fence=0;
    any_data=0; any_resource=0; pending=0; unread=0;
    for(k=0;k<W;k=k+1) begin
      s=(head+k)&MASK;
      op=ins[s][31:27]; rd=ins[s][26:22];
      kind=(op==`FADD || op==`FMUL)?2:(op==`LOAD || op==`STORE)?3:nint;
      data_wait=C?(!awake[srca[s]] || !awake[srcb[s]]):
        (pending[ins[s][21:17]] || pending[ins[s][16:12]] || pending[rd] || (POLICY==3 && unread[rd]));
      if(kind==3 && mem_fence && !used_ls) data_wait=1;
      resource_wait=(kind==2 && used_fp) || (kind==3 && used_ls) ||
        (op!=`FADD && op!=`FMUL && op!=`LOAD && op!=`STORE && nint>=NINT);
      if(k<count) begin
        if(!issued[s] && !stop_scan && !issue1) begin
          if(!data_wait && !resource_wait) begin
            if(!issue0) begin issue0=1; i0=s; unit0=kind; end
            else begin issue1=1; i1=s; unit1=kind; end
            case(kind)
              2: used_fp=1;
              3: used_ls=1;
              default: nint=nint+1;
            endcase
          end else begin
            if(data_wait) any_data=1; else any_resource=1;
            if(POLICY<2) stop_scan=1;
          end
        end
        if(!done[s] && !(finish0 && c0==s) && !(finish1 && c1==s) && rd!=0) pending[rd]=1;
        if(!issued[s]) begin
          if(ins[s][21:17]!=0) unread[ins[s][21:17]]=1;
          if(ins[s][16:12]!=0) unread[ins[s][16:12]]=1;
        end
        // No load can pass an older uncommitted store. An older load
        // must have sampled memory before a younger memory operation.
        if(op==`STORE || (op==`LOAD && !issued[s])) mem_fence=1;
      end
    end
  end
  wire [1:0] stall=redirect?3:(!issue1 && any_data)?1:
    (!issue1 && (any_resource || (valid && !blocked && !stopping && !put0)))?2:0;
  wire [7:0] ip0=pc[i0],ip1=pc[i1];
  wire [5:0] tag0=dst[i0],tag1=dst[i1];
  // Route the selected operands to shared physical execution units.
  wire [31:0] a0=(ftag0!=0 && ftag0==srca[i0])?result[c0]:
                      (ftag1!=0 && ftag1==srca[i0])?result[c1]:prf[srca[i0]],b0=(ftag0!=0 && ftag0==srcb[i0])?result[c0]:
                      (ftag1!=0 && ftag1==srcb[i0])?result[c1]:prf[srcb[i0]],x0=ins[i0];
  wire [31:0] a1=(ftag0!=0 && ftag0==srca[i1])?result[c0]:
                      (ftag1!=0 && ftag1==srca[i1])?result[c1]:prf[srca[i1]],b1=(ftag0!=0 && ftag0==srcb[i1])?result[c0]:
                      (ftag1!=0 && ftag1==srcb[i1])?result[c1]:prf[srcb[i1]],x1=ins[i1];
  wire use_second=(unit0!=0);
  wire [31:0] v0,v1,vf,vm;
  wire t0,tb;
  wire [7:0] p0,p1;
  integer_unit alu0(use_second?x1:x0,use_second?a1:a0,use_second?b1:b0,
                    use_second?ip1:ip0,v0,t0,p0);
  generate if(NINT>=2) begin: dual
    integer_unit alu1(x1,a1,b1,ip1,v1,tb,p1);
  end else begin: solo
    assign v1=0; assign tb=0; assign p1=0;
  end endgenerate
  fp_unit fpu((unit0==2?x0[31:27]:x1[31:27])==`FMUL,
              unit0==2?a0:a1,unit0==2?b0:b1,vf);
  load_store lsu(unit0==3?x0:x1,unit0==3?a0:a1,unit0==3?b0:b1,mem_in,raddr,vm);
  function [2:0] latency;
    input [4:0] opcode;
    begin
      case(opcode)
        `FADD,`LOAD: latency=2;
        `FMUL: latency=3;
        default: latency=1;
      endcase
    end
  endfunction
  integer n;
  always @(posedge clk) begin
    if(rst) begin
      head<=0; tail<=0; count<=0; free_rd<=0; free_wr<=0;
      fetch<=0; valid<=0; blocked<=0; stopping<=0; halted<=0; base<=0; d0<=0; d1<=0;
      issued<=0; done<=0; taken<=0; ready<={64{1'b1}};
      for(n=0;n<32;n=n+1) begin regs[n]<=0; rat[n]<=n; end
      for(n=0;n<64;n=n+1) prf[n]<=0;
      for(n=0;n<W;n=n+1) begin
        pool[n]<=32+n; ins[n]<=0; pc[n]<=0; left[n]<=0;
        srca[n]<=0; srcb[n]<=0; dst[n]<=0; old[n]<=0;
        address[n]<=0; destpc[n]<=0; result[n]<=0;
      end
    end else if(!halted) begin
      head<=(head+ret0+ret1)&MASK;
      tail<=(tail+put0+put1)&MASK;
      count<=count+put0+put1-ret0-ret1;
      if(C) begin
        free_rd<=(free_rd+alloc0+alloc1)&MASK;
        free_wr<=(free_wr+release0+release1)&MASK;
      end
      // Architectural effects and recycling are strictly in order.
      if(release0) begin
        regs[ri0[26:22]]<=rv0;
        if(C) pool[free_wr]<=old[head];
      end
      if(release1) begin
        regs[ri1[26:22]]<=rv1;
        if(C) pool[(free_wr+release0)&MASK]<=old[h1];
      end
      if((ret0 && ri0[31:27]==`HALT)||(ret1 && ri1[31:27]==`HALT)) halted<=1;
      for(n=0;n<W;n=n+1)
        if(issued[n] && !done[n] && left[n]>1) left[n]<=left[n]-1'b1;
      if(finish0) begin
        done[c0]<=1;
        if(dst[c0]!=0) begin prf[dst[c0]]<=result[c0]; ready[dst[c0]]<=1; end
      end
      if(finish1) begin
        done[c1]<=1;
        if(dst[c1]!=0) begin prf[dst[c1]]<=result[c1]; ready[dst[c1]]<=1; end
      end
      if(issue0) begin
        issued[i0]<=1; left[i0]<=latency(x0[31:27]);
        result[i0]<=unit0==3?vm:unit0==2?vf:v0;
        address[i0]<=raddr; taken[i0]<=unit0==0 && t0; destpc[i0]<=p0;
      end
      if(issue1) begin
        issued[i1]<=1; left[i1]<=latency(x1[31:27]);
        result[i1]<=unit1==3?vm:unit1==2?vf:unit1==1?v1:v0;
        address[i1]<=raddr;
        taken[i1]<=(unit1==0 && t0)||(unit1==1 && tb); destpc[i1]<=unit1==1?p1:p0;
      end
      if((!valid || put0) && !stopping) begin
        d0<=inst0; d1<=inst1; base<=fetch; valid<=1; fetch<=fetch+2;
      end
      if(put0) begin
        ins[tail]<=d0; pc[tail]<=base; issued[tail]<=0; done[tail]<=0;
        srca[tail]<=rat[d0[21:17]]; srcb[tail]<=rat[d0[16:12]];
        dst[tail]<=rd0==0?0:new0; old[tail]<=rat[rd0];
        if(C && alloc0) begin rat[rd0]<=new0; ready[new0]<=0; end
        if(single) begin valid<=0; fetch<=base+1'b1; end
        if(control(op0) || (put1 && control(op1))) blocked<=1;
        if(op0==`HALT || (put1 && op1==`HALT)) stopping<=1;
      end
      if(put1) begin
        ins[t1]<=d1; pc[t1]<=base+1'b1; issued[t1]<=0; done[t1]<=0;
        // Lane 1 sees lane 0's new mapping on RAW and WAW. WAR keeps
        // lane 0's old source because its tags were read before the swap.
        srca[t1]<=(C && raw_i && rd0==d1[21:17])?new0:rat[d1[21:17]];
        srcb[t1]<=(C && raw_i && rd0==d1[16:12])?new0:rat[d1[16:12]];
        old[t1]<=(C && waw_i)?new0:rat[rd1];
        dst[t1]<=rd1==0?0:new1;
        if(C && alloc1) begin rat[rd1]<=new1; ready[new1]<=0; end
      end
      if(br0 || br1) blocked<=0;
      if(redirect) begin valid<=0; fetch<=correct; end
    end
  end
endmodule
