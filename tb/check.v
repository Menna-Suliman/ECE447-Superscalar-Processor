`timescale 1ns/1ps
`include "isa.vh"
module check;
  parameter POLICY=2,W=8,NINT=2;
  reg clk=0,rst=1;
  always #5 clk=~clk;
  reg [31:0] rom[0:255],ram[0:255],initreg[0:31],goldreg[0:31],goldmem[0:255];
  reg [31:0] goldpc[0:4095],goldval[0:4095];
  reg [39:0] stores[0:4095];
  wire [7:0] fetch,raddr,waddr;
  wire [31:0] wdata;
  wire we,halted;
  wire [7:0] nextpc=fetch+8'd1;
`ifdef SCALAR
  scalar
`else
  superscalar #(.POLICY(POLICY),.W(W),.NINT(NINT))
`endif
    dut(clk,rst,rom[fetch],rom[nextpc],ram[raddr],fetch,raddr,waddr,we,wdata,halted);
  integer cycles=0,num=0,ns=0,total,nstores,i,fd,data=0,res=0,miss=0,pairs=0;
  integer uses[0:3];
  reg [31:0] cfg[0:2];
  task retire;
    input [7:0] pc;
    input [31:0] ins,val;
    begin
      if(num>=total || pc!==goldpc[num][7:0] || ins!==rom[pc] ||
         ((ins[26:22]!=0 || ins[31:27]==`STORE) && val!==goldval[num]))
        $fatal(1,"commit %0d cycle %0d PC %0d expected %0d val %h expected %h",
          num,cycles,pc,goldpc[num],val,goldval[num]);
      num=num+1;
    end
  endtask
  initial begin
    if(POLICY<-1 || POLICY>3 || !(W==4 || W==8 || W==16 || W==32) || !(NINT==1 || NINT==2 || NINT==4))
      $fatal(1,"invalid configuration POLICY=%0d W=%0d NINT=%0d",POLICY,W,NINT);
    // run.py writes cfg.hex: commit count, store count, save a waveform or not.
    $readmemh("cfg.hex",cfg); total=cfg[0]; nstores=cfg[1];
    if(^{cfg[0],cfg[1],cfg[2]}===1'bx) $fatal(1,"cfg.hex is missing or incomplete");
    $readmemh("rom.hex",rom); $readmemh("ram.hex",ram); $readmemh("init.hex",initreg);
    $readmemh("regs.hex",goldreg); $readmemh("mem.hex",goldmem);
    $readmemh("pc.hex",goldpc,0,total-1); $readmemh("val.hex",goldval,0,total-1);
    if(nstores>0) $readmemh("stores.hex",stores,0,nstores-1);
    for(i=0;i<4;i=i+1) uses[i]=0;
    fd=$fopen("trace.csv","w");
    $fdisplay(fd,"cycle,issue0,unit0,tag0,issue1,unit1,tag1,complete0,complete1,commit0,commit1,stall,raw,war,waw");
    if(cfg[2]!=0) begin $dumpfile("wave.vcd"); $dumpvars(0,check); end
    repeat(2) @(negedge clk);
    for(i=0;i<32;i=i+1) begin
      dut.regs[i]=initreg[i];
`ifndef SCALAR
      dut.prf[i]=initreg[i];
`endif
    end
    rst=0;
    while(!halted && cycles<30000) begin
      @(posedge clk);
      cycles=cycles+1;
      if(we) begin
        if(ns>=nstores || {waddr,wdata}!==stores[ns]) $fatal(1,"store %0d at cycle %0d",ns,cycles);
        ram[waddr]<=wdata; ns=ns+1;
      end
      if(dut.ret0) retire(dut.rp0,dut.ri0,dut.rv0);
      if(dut.ret1) retire(dut.rp1,dut.ri1,dut.rv1);
      if(dut.issue0) uses[dut.unit0]=uses[dut.unit0]+1;
      if(dut.issue1) begin uses[dut.unit1]=uses[dut.unit1]+1; pairs=pairs+1; end
      case(dut.stall)
        1: data=data+1;
        2: res=res+1;
        3: miss=miss+1;
      endcase
      $fdisplay(fd,"%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d",cycles,
        dut.issue0?dut.ip0:999,dut.unit0,dut.tag0,dut.issue1?dut.ip1:999,dut.unit1,dut.tag1,
        dut.finish0?dut.fp0:999,dut.finish1?dut.fp1:999,dut.ret0?dut.rp0:999,dut.ret1?dut.rp1:999,
        dut.stall,dut.raw,dut.war,dut.waw);
`ifndef SCALAR
      if(dut.count>W || (dut.issue1 && dut.unit1==dut.unit0)) $fatal(1,"window or resource invariant");
      if(POLICY==2) begin
        for(i=0;i<32;i=i+1)
          if(dut.rat[i]>=32+W || (i!=0 && dut.rat[i]==0)) $fatal(1,"bad mapping");
      end
`endif
      @(negedge clk);
    end
    if(!halted || num!=total || ns!=nstores || uses[0]+uses[1]+uses[2]+uses[3]!=total)
      $fatal(1,"timeout/count mismatch %d vs %d",num,total);
    for(i=0;i<32;i=i+1) if(dut.regs[i]!==goldreg[i]) $fatal(1,"register %0d mismatch",i);
    for(i=0;i<256;i=i+1) if(ram[i]!==goldmem[i]) $fatal(1,"memory %0d mismatch",i);
    $fclose(fd);
    $display("PASS %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d",cycles,num,data,res,miss,uses[0],uses[1],uses[2],uses[3],pairs);
    $finish;
  end
endmodule
