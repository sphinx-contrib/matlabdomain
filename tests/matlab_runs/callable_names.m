function callable_names(work)
%CALLABLE_NAMES Run which names MATLAB can call: keywords, and private files.
%   callable_names(WORK) builds small examples in the new folder WORK and
%   prints what MATLAB does with each. The output is recorded in
%   matlab-checks-19.md:
%
%   matlab -batch "cd('<this folder>'); callable_names('<new folder>')"
%
%   Each call stands in the code of a function file of its own. feval alone
%   is no test of it: feval reaches names that no code can write.

if isfolder(work), error('zq:work', '%s exists: give a new folder', work); end
mkdir(work);
start = pwd; oldPath = path; state = warning('off', 'all');
feature('hotlinks', 'off');
try
    names(work);
catch e
    restore(start, oldPath, state); rethrow(e);
end
restore(start, oldPath, state);
end

function names(work)
fprintf('MATLAB %s, %s\n', version, computer('arch'));
one = 'function r = %s(varargin)\nr = ''%s ran'';\nend\n';

title('1. method files named like a keyword');
R = fullfile(work, 'c1');
spill(R, '@ZqE/ZqE.m', 'classdef ZqE\nend\n');
spill(R, '@ZqE/end.m', 'function r = end(obj, k, n)\nr = 3;\nend\n');
spill(R, '@ZqE/subsref.m', 'function r = subsref(obj, s)\nd = 11:15;\nr = d(s.subs{1});\nend\n');
spill(R, '@ZqF/ZqF.m', 'classdef ZqF\nend\n');
spill(R, '@ZqF/for.m', 'function r = for(obj)\nr = 1;\nend\n');
spill(R, '@ZqS/ZqS.m', 'classdef ZqS\nend\n');
spill(R, '@ZqS/while.m', 'disp(''while ran'')\n');
spill(R, 'zqend.m', 'function r = zqend()\ne = ZqE;\nr = e(end);\nend\n');
spill(R, 'zqfor.m', 'function r = zqfor()\nr = for(ZqF);\nend\n');
spill(R, 'zqwhile.m', 'function r = zqwhile()\nr = 1;\nwhile(ZqS)\nend\n');
addpath(R); rehash;
say('e(end), @ZqE/end.m', attempt(@() zqend()));
say('for(obj), @ZqF/for.m', attempt(@() zqfor()));
say('feval(''for'', obj)', attempt(@() feval('for', ZqF)));
say('while(obj), @ZqS/while.m, a script', attempt(@() zqwhile()));
say('feval(''while'', obj)', attempt(@() feval('while', ZqS)));
say('methods(ZqE)', strjoin(methods('ZqE')', ', '));
say('methods(ZqF)', strjoin(methods('ZqF')', ', '));
say('methods(ZqS)', strjoin(methods('ZqS')', ', '));

title('2. files named like a keyword in a namespace');
R = fullfile(work, 'c2');
local = 'function zqlocal()\nend\n';
files = {'for', 'disp(''ran'')\n', 'a script'
    'while', [local 'disp(''ran'')\n'], 'a script whose local function comes first'
    'end', sprintf(one, 'end', 'end'), 'a function'
    'if', sprintf(one, 'if', 'if'), 'a function'
    'try', 'classdef try\nend\n', 'a class'};
for i = 1:size(files, 1)
    word = files{i, 1};
    spill(R, ['+zqn/' word '.m'], files{i, 2});
    spill(R, ['zqn_' word '.m'], ['function zqn_' word '()\nzqn.' word '\nend\n']);
end
spill(R, '+zqm/end.m', 'classdef end\nend\n');
spill(R, 'zqm_end.m', 'function zqm_end()\nzqm.end\nend\n');
addpath(R); rehash;
for i = 1:size(files, 1)
    say(['zqn.' files{i, 1} ', ' files{i, 3}], printed(['zqn_' files{i, 1}]));
end
say('zqm.end, a class', printed('zqm_end'));

title('2b. functions in files named like a keyword, declared with another name');
R = fullfile(work, 'c2b');
other = 'function r = zqother(varargin)\nr = ''%s ran'';\nend\n';
spill(R, '+zqo/switch.m', sprintf(other, 'switch'));
spill(R, '+zqo/end.m', sprintf(other, 'end'));
spill(R, '+zqo/case.m', 'classdef ZqOther\nend\n');
spill(R, '@ZqP/ZqP.m', 'classdef ZqP\nend\n');
spill(R, '@ZqP/switch.m', sprintf(other, 'switch'));
spill(R, '@ZqP/while.m', 'disp(''while ran'')\n');
spill(R, '@ZqP/zqplain.m', 'disp(''zqplain ran'')\n');
spill(R, 'if.m', sprintf(other, 'if'));
spill(R, 'private/try.m', sprintf(other, 'try'));
spill(R, 'zqoswitch.m', 'function r = zqoswitch()\nr = zqo.switch();\nend\n');
spill(R, 'zqoend.m', 'function r = zqoend()\nr = zqo.end();\nend\n');
spill(R, 'zqocase.m', 'function r = zqocase()\nr = class(zqo.case());\nend\n');
spill(R, 'zqpdot.m', 'function r = zqpdot()\np = ZqP;\nr = p.switch();\nend\n');
spill(R, 'zqpscript.m', 'function zqpscript()\np = ZqP;\np.while\nend\n');
spill(R, 'zqpplain.m', 'function zqpplain()\np = ZqP;\np.zqplain\nend\n');
spill(R, 'zqpcall.m', 'function r = zqpcall()\nr = switch(ZqP);\nend\n');
spill(R, 'zqotop.m', 'function r = zqotop()\nr = if();\nend\n');
spill(R, 'zqopriv.m', 'function r = zqopriv()\nr = try();\nend\n');
addpath(R); rehash;
say('zqo.switch()', attempt(@() zqoswitch()));
say('zqo.end()', attempt(@() zqoend()));
say('zqo.case(), a class', attempt(@() zqocase()));
say('p.switch(), @ZqP/switch.m', attempt(@() zqpdot()));
say('p.while, @ZqP/while.m, a script', printed('zqpscript'));
say('p.zqplain, @ZqP/zqplain.m, a script', printed('zqpplain'));
say('switch(p), @ZqP/switch.m', attempt(@() zqpcall()));
say('methods(ZqP)', strjoin(methods('ZqP')', ', '));
say('if(), at the top level', attempt(@() zqotop()));
say('try(), private/try.m', attempt(@() zqopriv()));

title('3. who sees the files of a private folder');
R = fullfile(work, 'c3');
T = fullfile(R, 'zqt');
spill(T, 'private/zqp.m', sprintf(one, 'zqp', 'zqp'));
spill(T, 'private/zqs.m', 'disp(''zqs ran'')\n');
spill(T, 'private/zqq.m', 'function r = zqq()\nr = zqp();\nend\n');
spill(T, 'private/zqd.m', 'function r = zqd()\nr = zqpp();\nend\n');
spill(T, 'private/private/zqpp.m', sprintf(one, 'zqpp', 'zqpp'));
spill(T, 'private/while.m', 'disp(''while ran'')\n');
spill(T, 'private/end.m', sprintf(one, 'end', 'end'));
spill(T, 'private/ZqK.m', 'classdef ZqK\nend\n');
spill(T, 'private/@ZqL/ZqL.m', 'classdef ZqL\nend\n');
spill(T, 'private/@ZqM/ZqM.m', 'function o = ZqM()\no = class(struct(''a'', 1), ''ZqM'');\nend\n');
spill(T, 'private/+zqr/zqg.m', sprintf(one, 'zqg', 'zqg'));
spill(T, 'private/zqinl.m', 'function r = zqinl()\nr = class(ZqL());\nend\n');
spill(T, 'private/zqinm.m', 'function r = zqinm()\nr = class(ZqM());\nend\n');
spill(T, 'private/zqing.m', 'function r = zqing()\nr = zqr.zqg();\nend\n');
spill(T, 'zqfromm.m', 'function r = zqfromm()\nr = class(ZqM());\nend\n');
spill(T, 'zqfromg.m', 'function r = zqfromg()\nr = zqr.zqg();\nend\n');
spill(T, 'zqvial.m', 'function r = zqvial()\nr = zqinl();\nend\n');
spill(T, 'zqviam.m', 'function r = zqviam()\nr = zqinm();\nend\n');
spill(T, 'zqviag.m', 'function r = zqviag()\nr = zqing();\nend\n');
spill(T, 'zqparent.m', 'function r = zqparent()\nr = zqp();\nend\n');
spill(T, 'zqscript.m', 'function zqscript()\nzqs\nend\n');
spill(T, 'zqchain.m', 'function r = zqchain()\nr = zqq();\nend\n');
spill(T, 'zqdeep.m', 'function r = zqdeep()\nr = zqd();\nend\n');
spill(T, 'zqclass.m', 'function r = zqclass()\nr = class(ZqK());\nend\n');
spill(T, 'zqfolder.m', 'function r = zqfolder()\nr = class(ZqL());\nend\n');
spill(T, 'zqword.m', 'function zqword()\nwhile\nend\n');
spill(T, 'zqlast.m', 'function r = zqlast()\nr = end();\nend\n');
spill(T, 'sub/zqsub.m', 'function r = zqsub()\nr = zqp();\nend\n');
spill(T, '+zqns/zqf.m', 'function r = zqf()\nr = zqp();\nend\n');
spill(T, '@ZqC/ZqC.m', 'classdef ZqC\nmethods\nfunction r = up(o)\nr = zqp();\nend\nfunction r = own(o)\nr = zqcp();\nend\nend\nend\n');
spill(T, '@ZqC/private/zqcp.m', sprintf(one, 'zqcp', 'zqcp'));
addpath(T, fullfile(T, 'sub')); rehash;
say('a function of the parent folder', attempt(@() zqparent()));
say('the same, a private script', printed('zqscript'));
say('a private function', attempt(@() zqchain()));
say('a private function, for private/private/', attempt(@() zqdeep()));
say('a function of a subfolder', attempt(@() zqsub()));
say('a function of a namespace folder', attempt(@() zqns.zqf()));
say('a method, for the folder above @ZqC', attempt(@() up(ZqC)));
say('a method, for @ZqC/private/', attempt(@() own(ZqC)));
say('the parent folder, for a private class', attempt(@() zqclass()));
say('the same, for private/@ZqL/', attempt(@() zqfolder()));
say('the same, for private/@ZqM/ without classdef', attempt(@() zqfromm()));
say('the same, for private/+zqr/zqg.m', attempt(@() zqfromg()));
say('a private function, for private/@ZqL/', attempt(@() zqvial()));
say('the same, for private/@ZqM/ without classdef', attempt(@() zqviam()));
say('the same, for private/+zqr/zqg.m', attempt(@() zqviag()));
say('the parent folder, for private/while.m, a script', printed('zqword'));
say('the same, for private/end.m, a function', attempt(@() zqlast()));
cd(T);
say('command line, the parent as current folder', attempt(@() evalin('base', 'zqp()')));
cd(fullfile(T, 'private'));
say('command line, private/ as current folder', attempt(@() evalin('base', 'zqq()')));
cd(work);

title('3b. below a namespace or class folder in a private folder');
R = fullfile(work, 'c3b');
spill(R, 'private/+zqu/+zqv/zqa.m', sprintf(one, 'zqa', 'zqa'));
spill(R, 'private/+zqu/@ZqN/ZqN.m', 'classdef ZqN\nend\n');
spill(R, 'private/+zqu/x/zqb.m', sprintf(one, 'zqb', 'zqb'));
spill(R, 'private/@ZqR/ZqR.m', 'classdef ZqR\nend\n');
spill(R, 'private/@ZqR/x/zqc.m', sprintf(one, 'zqc', 'zqc'));
spill(R, 'private/y/zqe.m', sprintf(one, 'zqe', 'zqe'));
spill(R, 'private/y/+zqw/zqh.m', sprintf(one, 'zqh', 'zqh'));
spill(R, 'private/y/@ZqT/ZqT.m', 'classdef ZqT\nend\n');
spill(R, 'private/zqina.m', 'function r = zqina()\nr = zqu.zqv.zqa();\nend\n');
spill(R, 'private/zqinn.m', 'function r = zqinn()\nr = class(zqu.ZqN());\nend\n');
spill(R, 'private/+zqu/private/zqi.m', sprintf(one, 'zqi', 'zqi'));
spill(R, 'private/private/zqj.m', sprintf(one, 'zqj', 'zqj'));
spill(R, 'private/zqini.m', 'function r = zqini()\nr = zqi();\nend\n');
spill(R, 'zqcalli.m', 'function r = zqcalli()\nr = zqini();\nend\n');
spill(R, 'zqcallj.m', 'function r = zqcallj()\nr = zqj();\nend\n');
spill(R, 'zqcalla.m', 'function r = zqcalla()\nr = zqina();\nend\n');
spill(R, 'zqcalln.m', 'function r = zqcalln()\nr = zqinn();\nend\n');
spill(R, 'zqcallb.m', 'function r = zqcallb()\nr = zqb();\nend\n');
spill(R, 'zqcallc.m', 'function r = zqcallc()\nr = zqc();\nend\n');
spill(R, 'zqcalle.m', 'function r = zqcalle()\nr = zqe();\nend\n');
spill(R, 'zqcallh.m', 'function r = zqcallh()\nr = zqw.zqh();\nend\n');
spill(R, 'zqcallt.m', 'function r = zqcallt()\nr = class(ZqT());\nend\n');
addpath(R, fullfile(R, 'private', '+zqu', 'x'), fullfile(R, 'private', '@ZqR', 'x'), ...
    fullfile(R, 'private', 'y')); rehash;
say('a private function, for private/+zqu/+zqv/zqa.m', attempt(@() zqcalla()));
say('the same, for private/+zqu/@ZqN/', attempt(@() zqcalln()));
say('the same, for private/+zqu/private/zqi.m', attempt(@() zqcalli()));
say('the parent folder, for private/private/zqj.m', attempt(@() zqcallj()));
say('private/+zqu/x/ on the path, zqb.m', attempt(@() zqcallb()));
say('private/@ZqR/x/ on the path, zqc.m', attempt(@() zqcallc()));
say('private/y/ on the path, zqe.m', attempt(@() zqcalle()));
say('the same, y/+zqw/zqh.m', attempt(@() zqcallh()));
say('the same, y/@ZqT/', attempt(@() zqcallt()));

title('3c. in the private folder of a namespace, a class and a plain folder');
R = fullfile(work, 'c3c');
call = 'function r = %s()\nr = %s;\nend\n';
spill(R, '+zqn3/zqc1.m', sprintf(call, 'zqc1', 'zqn31()'));
spill(R, '+zqn3/zqc2.m', sprintf(call, 'zqc2', 'zqq3.zqn32()'));
spill(R, '+zqn3/zqc3.m', sprintf(call, 'zqc3', 'class(ZqN3())'));
spill(R, '+zqn3/zqc4.m', sprintf(call, 'zqc4', 'zqn34()'));
spill(R, '+zqn3/private/zqn31.m', sprintf(one, 'zqn31', 'zqn31'));
spill(R, '+zqn3/private/+zqq3/zqn32.m', sprintf(one, 'zqn32', 'zqn32'));
spill(R, '+zqn3/private/@ZqN3/ZqN3.m', 'classdef ZqN3\nend\n');
spill(R, '+zqn3/private/private/zqn34.m', sprintf(one, 'zqn34', 'zqn34'));
spill(R, '@ZqD3/ZqD3.m', ['classdef ZqD3\nmethods\n', ...
    'function r = zqm2(o)\nr = zqq4.zqd32();\nend\n', ...
    'function r = zqm3(o)\nr = class(ZqI3());\nend\n', ...
    'function r = zqm4(o)\nr = zqd34();\nend\nend\nend\n']);
spill(R, '@ZqD3/private/+zqq4/zqd32.m', sprintf(one, 'zqd32', 'zqd32'));
spill(R, '@ZqD3/private/@ZqI3/ZqI3.m', 'classdef ZqI3\nend\n');
spill(R, '@ZqD3/private/private/zqd34.m', sprintf(one, 'zqd34', 'zqd34'));
spill(R, 'private/zqa1.m', sprintf(one, 'zqa1', 'zqa1'));
spill(R, 'private/x/zqa2.m', sprintf(call, 'zqa2', 'zqa3()'));
spill(R, 'private/x/zqa4.m', sprintf(call, 'zqa4', 'zqa1()'));
spill(R, 'private/x/private/zqa3.m', sprintf(one, 'zqa3', 'zqa3'));
spill(R, '+for/zqe1.m', sprintf(call, 'zqe1', 'zqe2()'));
spill(R, '+for/private/zqe2.m', sprintf(one, 'zqe2', 'zqe2'));
spill(R, 'private/x/+for/zqe3.m', sprintf(one, 'zqe3', 'zqe3'));
spill(R, 'zqcall1.m', sprintf(call, 'zqcall1', 'for.zqe1()'));
addpath(R, fullfile(R, 'private', 'x')); rehash;
say('+zqn3/zqc1.m, for +zqn3/private/zqn31.m', attempt(@() zqn3.zqc1()));
say('the same, for +zqn3/private/+zqq3/zqn32.m', attempt(@() zqn3.zqc2()));
say('the same, for +zqn3/private/@ZqN3/', attempt(@() zqn3.zqc3()));
say('the same, for +zqn3/private/private/zqn34.m', attempt(@() zqn3.zqc4()));
say('a method, for @ZqD3/private/+zqq4/zqd32.m', attempt(@() zqm2(ZqD3)));
say('the same, for @ZqD3/private/@ZqI3/', attempt(@() zqm3(ZqD3)));
say('the same, for @ZqD3/private/private/zqd34.m', attempt(@() zqm4(ZqD3)));
say('private/x/ on the path, for private/x/private/zqa3.m', attempt(@() zqa2()));
say('the same, for private/zqa1.m', attempt(@() zqa4()));
say('for.zqe1(), +for/zqe1.m', attempt(@() zqcall1()));
say('feval(''for.zqe1''), which calls +for/private/zqe2.m', attempt(@() feval('for.zqe1')));
say('feval(''for.zqe3''), private/x/+for/zqe3.m', attempt(@() feval('for.zqe3')));

title('4. a class without classdef, a converter, and how a method is called');
R = fullfile(work, 'c4');
spill(R, '@ZqOld/ZqOld.m', 'function o = ZqOld()\no = class(struct(''a'', 1), ''ZqOld'');\nend\n');
spill(R, '@ZqOld/zqshow.m', 'function r = zqshow(o)\nr = ''zqshow of ZqOld ran'';\nend\n');
spill(R, '+zqk/Conv.m', 'classdef Conv\nend\n');
spill(R, '@ZqV/ZqV.m', 'classdef ZqV\nmethods\nfunction r = zqk.Conv(o)\nr = zqk.Conv();\nend\nend\nend\n');
spill(R, '@ZqV/zqrun.m', 'function r = zqrun(o)\nr = ''zqrun ran'';\nend\n');
addpath(R); rehash;
say('class(ZqOld)', attempt(@() class(ZqOld)));
say('zqshow(ZqOld)', attempt(@() zqshow(ZqOld)));
say('methods(ZqOld)', strjoin(methods('ZqOld')', ', '));
say('methods(ZqV)', strjoin(methods('ZqV')', ', '));
say('zqrun(ZqV)', attempt(@() zqrun(ZqV)));
say('ZqV.zqrun(ZqV)', attempt(@() ZqV.zqrun(ZqV)));
end

% --- Helpers ------------------------------------------------------------------

function r = attempt(call)
%ATTEMPT Return what a call gives as text, or its error identifier.
try
    r = call();
    if isnumeric(r), r = num2str(r); end
catch e
    r = e.identifier;
end
end

function r = printed(name)
%PRINTED Return what a function without outputs prints, or its error identifier.
try
    r = strtrim(evalc(name));
    r = strjoin(strsplit(r, '\s*\n\s*', 'DelimiterType', 'RegularExpression'), ' / ');
catch e
    r = e.identifier;
end
if isempty(r), r = 'nothing printed, no error'; end
end

function title(text)
fprintf('\n## %s\n', text);
end

function say(label, value)
fprintf('  %s: %s\n', label, value);
end

function spill(folder, name, text)
file = fullfile(folder, name);
if ~isfolder(fileparts(file)), mkdir(fileparts(file)); end
id = fopen(file, 'w');
fprintf(id, text);
fclose(id);
end

function restore(start, oldPath, state)
cd(start); path(oldPath); warning(state);
end
