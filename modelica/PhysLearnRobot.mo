// 発展編 05 章: 電池・配線・サーボ・関節・しっぽをつないだモデル。
// 値はすべて設計の出発点（仮）。サーボの仕様は ServoData の 1 か所で差し替える。
package PhysLearnRobot
  import Modelica.Units.SI;

  record ServoData "仕様書の 4 つの値。既定は脚型の FEETECH STS3215-C018 の 12 V の欄（出典は 05 章）"
    extends Modelica.Icons.Record;
    parameter SI.Voltage V = 12 "仕様を測った電圧";
    parameter SI.Torque tauStall = 30*9.80665/100 "ストールトルク（30 kg·cm）";
    parameter SI.AngularVelocity w0 = 3.14159265358979/3/0.222 "無負荷速度（0.222 s/60°）";
    parameter SI.Current Istall = 2.7 "ストール電流";
    parameter SI.Current I0 = 0.18 "無負荷電流";
    parameter Real n = 345 "減速比";
    parameter SI.Inertia Jm = 1e-7 "ローターの慣性（仮・未確認）";
    parameter SI.Inductance L = 1e-4 "巻線のインダクタンス（仮・未確認）";
  end ServoData;

  record C001 = ServoData(
    V = 6, tauStall = 16.5*9.80665/100, w0 = 3.14159265358979/3/0.238, Istall = 2.0, I0 = 0.13)
    "比較用の STS3215-C001 の 6 V の欄";

  model ServoDrive "H ブリッジ（平均値）+ DC モーター + 減速機。N 個が同じ動きをすると電源の電流は N 倍"
    parameter ServoData data;
    parameter Integer N = 1 "同時に同じ動きをするサーボの数";
    final parameter SI.Resistance R = data.V/data.Istall;
    final parameter Real K(unit = "V.s/rad") = (data.V - R*data.I0)/data.w0 "出力軸で見た逆起電力の定数";
    final parameter Real eta = data.tauStall/(K*(data.Istall - data.I0)) "減速機の効率";
    final parameter SI.Torque tauf = eta*K*data.I0 "出力軸で見た摩擦トルク";

    Modelica.Blocks.Interfaces.RealInput u "duty（-1〜1 の外は切り詰める）";
    Modelica.Electrical.Analog.Interfaces.PositivePin p;
    Modelica.Electrical.Analog.Interfaces.NegativePin n;
    Modelica.Mechanics.Rotational.Interfaces.Flange_b flange "出力軸";

    Modelica.Electrical.Analog.Sources.SignalVoltage vm "モーターにかかる平均電圧";
    Modelica.Electrical.Analog.Sources.SignalCurrent ibus "電源から引く電流";
    Modelica.Electrical.Analog.Basic.Resistor res(R = R);
    Modelica.Electrical.Analog.Basic.Inductor ind(L = data.L, i(start = 0, fixed = true));
    Modelica.Electrical.Analog.Basic.RotationalEMF emf(k = K/data.n);
    Modelica.Mechanics.Rotational.Components.Inertia rotor(J = data.Jm);
    Modelica.Mechanics.Rotational.Components.LossyGear gear(
      ratio = data.n, lossTable = [0, eta, eta, 0, 0]) "かみ合いの損失（トルクに比例）";
    Modelica.Mechanics.Rotational.Components.BearingFriction fric(
      tau_pos = [0, tauf]) "一定の摩擦（止まっている間は固着）";
    Real duty;
  equation
    assert(eta <= 1, "仕様の 4 つの値が矛盾している（減速機の効率が 1 を超える）");
    duty = max(-1, min(1, u));
    vm.v = duty*(p.v - n.v);
    ibus.i = N*duty*ind.i "平均値の H ブリッジは電力を保存する";
    connect(ibus.p, p);
    connect(ibus.n, n);
    connect(vm.p, res.p);
    connect(res.n, ind.p);
    connect(ind.n, emf.p);
    connect(emf.n, vm.n);
    connect(vm.n, n);
    connect(emf.flange, rotor.flange_a);
    connect(rotor.flange_b, gear.flange_a);
    connect(gear.flange_b, fric.flange_a);
    connect(fric.flange_b, flange);
  end ServoDrive;

  model ServoBench "台の上の試験。仕様書の値に戻るかを確かめる"
    replaceable parameter ServoData data constrainedby ServoData;
    parameter Integer N = 1 "ストールさせるサーボの数";
    parameter SI.Resistance Rs = 0 "電池と配線の抵抗の合計";
    parameter Real vScale = 1 "試験の電源電圧 ÷ data.V";
    ServoDrive stall(data = data, N = N) "とても重い円板を回し始める（ほぼストール）";
    ServoDrive free(data = data) "出力軸は何も付けない";
    Modelica.Electrical.Analog.Sources.ConstantVoltage bat(V = vScale*data.V);
    Modelica.Electrical.Analog.Basic.Resistor rs(R = Rs);
    Modelica.Electrical.Analog.Sources.ConstantVoltage ideal(V = vScale*data.V);
    Modelica.Electrical.Analog.Basic.Ground gnd;
    Modelica.Mechanics.Rotational.Components.Inertia heavy(
      J = 1000, phi(start = 0, fixed = true), w(start = 0, fixed = true))
      "固定にすると摩擦の値が決まらないので、ほとんど動かない慣性にする";
    Real tauOut "stall の出力軸のトルク";
  equation
    tauOut = heavy.J*heavy.a;
    stall.u = 1;
    free.u = 1;
    connect(bat.p, rs.p);
    connect(rs.n, stall.p);
    connect(stall.n, bat.n);
    connect(ideal.p, free.p);
    connect(free.n, ideal.n);
    connect(bat.n, gnd.p);
    connect(ideal.n, gnd.p);
    connect(stall.flange, heavy.flange_a);
  end ServoBench;

  model LegJoint "電池 → 配線 → サーボ → 腕と荷重。N 本の関節を G 組に分け、組ごとに dt ずつ遅らせて動かす"
    replaceable parameter ServoData data constrainedby ServoData;
    parameter Integer N = 12 "サーボの数（G で割り切れる数）";
    parameter Integer G = 1 "組の数（変えるにはビルドし直す）";
    parameter SI.Time dt = 0.05 "組と組の動き始めのずれ";
    parameter SI.Voltage Voc = 9.9 "電池の開放電圧（LiFe 3 セル）";
    parameter SI.Resistance Rbat = 0.125 "電池の内部抵抗（仮）";
    parameter SI.Resistance Rwire = 0.2 "ヒューズ・MOSFET・スイッチ・線（仮）";
    parameter SI.Voltage vReg = 5.08 "サーボのドライバーボードの降圧の出力";
    parameter SI.Voltage vInMin = 4.4 "この降圧が止まる入力の電圧（03 章の計算。未確認）";
    parameter SI.Voltage vSeries = 0.4 "ボードの DC IN の手前に入れるダイオード 1S4 の順方向電圧（仮）";
    parameter SI.Voltage vDiode = 0.4 "ボードのダイオードの順方向電圧（仮）";
    parameter SI.Mass m = 0.99 "関節 1 つが支える荷重（4 足のトロット: 1.98 kg の半分。仮）";
    parameter SI.Length r = 0.06 "関節から荷重までの水平の長さ（もも 60 mm。仮）";
    parameter SI.Angle q0 = -0.5 "はじめの角度（水平が 0、上が正）";
    parameter SI.Angle q1 = 0.5 "目標の角度";
    parameter SI.Time tStart = 0.3 "最初の組の目標を変える時刻";
    parameter SI.Time tRamp = 1e-3 "目標を q0 から q1 まで動かす時間";
    parameter Real Kp = 5 "位置の制御 duty/rad（仮）";
    parameter Real Kd = 0.2 "位置の制御 duty/(rad/s)（仮）";

    Modelica.Electrical.Analog.Sources.ConstantVoltage bat(V = Voc);
    Modelica.Electrical.Analog.Basic.Resistor rbat(R = Rbat);
    Modelica.Electrical.Analog.Basic.Resistor rwire(R = Rwire);
    Modelica.Electrical.Analog.Basic.Ground gnd;
    ServoDrive servo[G](each data = data, each N = div(N, G));
    Modelica.Mechanics.Rotational.Components.Inertia arm[G](
      each J = m*r^2, each phi(start = q0, fixed = true), each w(start = 0, fixed = true));
    Modelica.Mechanics.Rotational.Sources.Torque gravity[G];

    Real qRef[G], vBus, vXiao, iBat;
    Real Ein(start = 0, fixed = true) "電池の起電力が出したエネルギー";
    Real Eloss(start = 0, fixed = true) "抵抗と減速機で熱になったエネルギー";
    Real Estore "運動・位置・コイルに蓄えたエネルギー";
  protected
    parameter Real g = 9.81;
  equation
    for i in 1:G loop
      qRef[i] = q0 + (q1 - q0)*max(0, min(1, (time - tStart - (i - 1)*dt)/tRamp));
      servo[i].u = Kp*(qRef[i] - arm[i].phi) - Kd*arm[i].w;
      gravity[i].tau = -m*g*r*cos(arm[i].phi);
      connect(rwire.n, servo[i].p);
      connect(servo[i].n, bat.n);
      connect(servo[i].flange, arm[i].flange_a);
      connect(gravity[i].flange, arm[i].flange_b);
    end for;
    vBus = rwire.n.v;
    vXiao = if vBus - vSeries >= vInMin then vReg - vDiode else 0
      "XIAO の 5V ピン（3.3 V レギュレーターの手前）の見積もり";
    iBat = rbat.i;
    der(Ein) = Voc*iBat;
    der(Eloss) = (Rbat + Rwire)*iBat^2 + sum(
      servo[i].N*(servo[i].R*servo[i].ind.i^2 + servo[i].gear.lossPower + servo[i].fric.lossPower) for i in 1:G);
    Estore = sum(
      servo[i].N*(0.5*arm[i].J*arm[i].w^2 + 0.5*servo[i].rotor.J*servo[i].rotor.w^2
        + m*g*r*sin(arm[i].phi) + 0.5*servo[i].ind.L*servo[i].ind.i^2) for i in 1:G);
    connect(bat.p, rbat.p);
    connect(rbat.n, rwire.p);
    connect(bat.n, gnd.p);
  end LegJoint;

  model LegC001 "比較用: STS3215-C001 とニッケル水素 5 本（6 V）"
    extends LegJoint(redeclare parameter C001 data, Voc = 6, vSeries = 0);
  end LegC001;

  model LegStagger "24 個を 8 個ずつ 3 組に分けて、ずらして動かす"
    extends LegJoint(N = 24, G = 3);
  end LegStagger;

  model BenchC001
    extends ServoBench(redeclare parameter C001 data);
  end BenchC001;

  model TailPitch "車軸まわりに傾く車体と、しっぽの平面 2 体。車輪は床に固定と仮定"
    parameter ServoData data(
      V = 6, tauStall = 11*9.80665/100, w0 = 3.14159265358979/3/0.15,
      Istall = 2.5, I0 = 0.17) "しっぽのサーボ MG996R（6 V）。ストール電流の出どころは 05 章";
    parameter Boolean active = true "false: しっぽの角度を 0 に保つ。true: 車体の傾きで振る";
    parameter Boolean swing = false "true: 傾きを見ずに、しっぽを phiSwing へ動かす（保存の確かめ）";
    parameter SI.Acceleration g = 9.81;
    parameter SI.Angle theta0 = 0.05 "はじめの車体の傾きの、釣り合いの姿勢からのずれ（正 = 前が上がる）";
    // 寸法と質量の既定値は cad/dimensions.csv の「発展編 しっぽ…」の行から計算した値。plot_robot.py は表を読んで上書きする
    parameter SI.Mass mb = 0.405 "車体と電池としっぽのサーボ（仮）";
    parameter SI.Length xb = -0.001358 "車軸から車体の重心まで、前後";
    parameter SI.Length hb = 0.064444 "車軸から車体の重心の高さ";
    parameter SI.Inertia Ib = 5.9413e-4 "車体の重心まわりの慣性";
    parameter SI.Length xj = -0.01 "しっぽの付け根の位置（前が正）";
    parameter SI.Length hj = 0.02 "しっぽの付け根の高さ";
    parameter SI.Length l = 0.18 "しっぽの長さ";
    parameter SI.Mass mrod = 0.020 "棒";
    parameter SI.Mass mtip = 0.050 "先のおもり";
    final parameter SI.Angle thetaEq = atan(
      (mb*xb + mrod*(xj - l/2) + mtip*(xj - l))/(mb*hb + (mrod + mtip)*hj))
      "しっぽが水平のとき、全体の重心が車軸の真上に来る傾き（しっぽの分だけ前に傾く）";
    parameter SI.Angle phiSwing = 1.0;
    parameter Real kth = 58 "duty/rad（仮。線形化した式の LQR の値を丸めた）";
    parameter Real kdth = 7 "duty/(rad/s)（仮）";
    parameter Real kphi = 12 "しっぽの角度の戻し（仮）";
    parameter Real kdphi = 2.7 "しっぽの角速度の戻し（仮）";

    inner Modelica.Mechanics.MultiBody.World world(
      g = g, n = {0, -1, 0}, enableAnimation = false);
    Modelica.Mechanics.MultiBody.Joints.Revolute axle(
      n = {0, 0, 1}, phi(start = thetaEq + theta0, fixed = true), w(start = 0, fixed = true));
    Modelica.Mechanics.MultiBody.Parts.Body car(
      m = mb, r_CM = {xb, hb, 0}, I_11 = Ib, I_22 = Ib, I_33 = Ib);
    Modelica.Mechanics.MultiBody.Parts.FixedTranslation toJoint(r = {xj, hj, 0});
    Modelica.Mechanics.MultiBody.Joints.Revolute tail(
      n = {0, 0, 1}, useAxisFlange = true, phi(start = 0, fixed = true), w(start = 0, fixed = true));
    Modelica.Mechanics.MultiBody.Parts.Body rod(
      m = mrod, r_CM = {-l/2, 0, 0}, I_11 = 1e-9,
      I_22 = mrod*l^2/12 + 1e-9, I_33 = mrod*l^2/12 + 1e-9);
    Modelica.Mechanics.MultiBody.Parts.Body tip(
      m = mtip, r_CM = {-l, 0, 0}, I_11 = 1e-9, I_22 = 1e-9, I_33 = 1e-9);
    ServoDrive servo(data = data) "MG996R を、duty で直接動かせるモーターと見なす（05 章）";
    Modelica.Electrical.Analog.Sources.ConstantVoltage bat(V = data.V);
    Modelica.Electrical.Analog.Basic.Ground gnd;
  equation
    servo.u = if swing then 3*(phiSwing - tail.phi) - 0.3*tail.w
      elseif active then kth*(axle.phi - thetaEq) + kdth*axle.w + kphi*tail.phi + kdphi*tail.w
      else -5*tail.phi - 0.2*tail.w;
    connect(world.frame_b, axle.frame_a);
    connect(axle.frame_b, car.frame_a);
    connect(axle.frame_b, toJoint.frame_a);
    connect(toJoint.frame_b, tail.frame_a);
    connect(tail.frame_b, rod.frame_a);
    connect(tail.frame_b, tip.frame_a);
    connect(servo.flange, tail.axis);
    connect(bat.p, servo.p);
    connect(bat.n, servo.n);
    connect(bat.n, gnd.p);
    when abs(axle.phi - thetaEq) > 0.5 and not swing then
      terminate("車体が釣り合いの姿勢から 0.5 rad を超えて倒れた");
    end when;
  end TailPitch;
end PhysLearnRobot;
