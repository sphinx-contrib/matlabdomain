function file_kinds(work)
%FILE_KINDS Run what MATLAB takes a file for: script, function, or read by name.
%   file_kinds(WORK) builds small examples in the new folder WORK and prints
%   what MATLAB does with each. The output is recorded in matlab-checks-17.md:
%
%   matlab -batch "cd('<this folder>'); file_kinds('<new folder>')"
%
%   Section 4 starts MATLAB three more times.

if isfolder(work), error('zq:work', '%s exists: give a new folder', work); end
mkdir(work);
start = pwd; oldPath = path;
feature('hotlinks', 'off'); warning('off', 'backtrace');
try
    kinds(work);
catch e
    restore(start, oldPath); rethrow(e);
end
restore(start, oldPath);
end

function kinds(work)
fprintf('MATLAB %s, %s\n', version, computer('arch'));

title('1. empty files, files of comments, and files with code');
R = fullfile(work, 'c1');
files = {'zqempty', '', 'no byte at all'
    'zqblank', ' \n\t\n\n', 'white space only'
    'zqhelp', '%% ZQHELP Help only.\n', 'a comment only'
    'zqscript', '%% ZQSCRIPT A script.\ndisp(''ran'')\n', 'a script'
    'zqfun', 'function r = zqfun()\n%% ZQFUN A function.\nr = 1;\nend\n', 'a function'};
for i = 1:size(files, 1), spill(R, [files{i, 1} '.m'], files{i, 2}); end
addpath(R); rehash;
for i = 1:size(files, 1), kind(files{i, 1}, files{i, 3}); end

title('2. local functions first, code after them');
R = fullfile(work, 'c2');
top = 'function r = zqh()\n%% ZQH Help inside the local function.\nr = 7;\nend\n';
files = {'zqtop', ['%% ZQTOP Help at the top.\n\n' top '\ndisp(zqh())\n'], 'a comment block at the top'
    'zqtouch', ['%% ZQTOUCH Help that touches the function.\n' top '\ndisp(zqh())\n'], 'a block that touches the function'
    'zqnotop', [top '%% A comment.\ndisp(zqh())\n'], 'no block at the top'
    'zqtwo', [top 'function zqi()\nend\ndisp(zqh())\n'], 'two functions, then code'
    'zqcomment', [top '%% A comment.\n'], 'only a comment after the function'
    'zqextra', [top 'end\n'], 'one end too many'
    'zqbroken', [top 'disp(zqh()\n'], 'code after it that does not parse'};
for i = 1:size(files, 1), spill(R, [files{i, 1} '.m'], files{i, 2}); end
addpath(R); rehash;
for i = 1:size(files, 1), kind(files{i, 1}, files{i, 3}); end

title('3. a P-file or a MEX file of the same name beside the .m file');
R = fullfile(work, 'c3');
spill(R, 'zqphelp.m', 'function r = zqphelp()\nr = ''the P-file ran'';\nend\n');
spill(R, 'zqpcode.m', 'function r = zqpcode()\nr = ''the P-file ran'';\nend\n');
spill(R, 'zqponly.m', 'function r = zqponly()\nr = ''the P-file ran'';\nend\n');
cd(R);
pcode('zqphelp.m', 'zqpcode.m', 'zqponly.m');
delete('zqphelp.m', 'zqpcode.m', 'zqponly.m');
spill(R, 'zqphelp.m', '%% ZQPHELP Help only, beside a P-file.\n');
spill(R, 'zqpcode.m', 'function r = zqpcode()\n%% ZQPCODE A function beside a P-file.\nr = ''the .m file ran'';\nend\n');
shipped = dir(fullfile(matlabroot, 'toolbox', 'matlab', '**', ['*.' mexext]));
copyfile(fullfile(shipped(1).folder, shipped(1).name), fullfile(R, ['zqmex.' mexext]));
spill(R, 'zqmex.m', '%% ZQMEX Help only, beside a MEX file.\n');
cd(work);
addpath(R); rehash;
for n = {'zqphelp', 'zqpcode', 'zqponly', 'zqmex'}
    fprintf('%s\n', n{1});
    say('which', tidy(which(n{1}), R));
    say('exist', exist(n{1}));
    if ~strcmp(n{1}, 'zqmex'), say('r = f()', attempt(@() feval(n{1}))); end
    say('help', oneline(help(n{1})));
end

title('4. startup.m and finish.m in the folder MATLAB starts in');
cases = {'lower', 'startup.m', 'finish.m'; 'mixed', 'Startup.m', 'Finish.m'};
for i = 1:2
    R = fullfile(work, 'c4', cases{i, 1});
    spill(R, cases{i, 2}, 'disp(''startup ran'')\n');
    spill(R, cases{i, 3}, 'disp(''finish ran'')\n');
    say([cases{i, 2} ', ' cases{i, 3}], started(R, 'disp(''body'')'));
end
R = fullfile(work, 'c4', 'space');
spill(R, '+zqs/startup.m', 'function r = startup()\nr = ''zqs.startup ran'';\nend\n');
say('+zqs/startup.m', started(R, 'disp(''body''), disp(zqs.startup())'));

title('5. Contents.m, startup.m and finish.m by place and letter case');
R = fullfile(work, 'c5');
spill(R, 'zqupper/Contents.m', '%% Folder help from Contents.m\n');
spill(R, 'zqupper/zquf.m', 'function zquf()\n%% ZQUF A function.\nend\n');
spill(R, 'zqlower/contents.m', '%% Text from contents.m\n');
spill(R, 'zqlower/zqlf.m', 'function zqlf()\n%% ZQLF A function.\nend\n');
spill(R, '+zqns/Contents.m', '%% Namespace help from Contents.m\n');
spill(R, '+zqns/startup.m', 'function r = startup()\n%% STARTUP A function.\nr = ''zqns.startup ran'';\nend\n');
spill(R, '@ZqG/ZqG.m', 'classdef ZqG\n%% ZQG A class.\nend\n');
spill(R, '@ZqG/finish.m', 'function r = finish(~)\n%% FINISH A method.\nr = ''finish ran as a method'';\nend\n');
spill(R, '@ZqG/Contents.m', 'function r = Contents(~)\n%% CONTENTS A method.\nr = ''Contents ran as a method'';\nend\n');
addpath(R, fullfile(R, 'zqupper'), fullfile(R, 'zqlower')); rehash;
for n = {'zqupper', 'zqlower', 'zqns', 'ZqG'}, say(['help ' n{1}], oneline(help(n{1}))); end
say('zqns.startup()', attempt(@() zqns.startup()));
say('finish(ZqG())', attempt(@() finish(ZqG())));
say('Contents(ZqG())', attempt(@() Contents(ZqG())));
say('methods(''ZqG'')', strjoin(sort(methods('ZqG'))', ' '));

title('6. the first line of code and the rest do not agree');
R = fullfile(work, 'c6');
files = {'zqvar', 'function = 1;\n', 'function = 1;'
    'zqclass', 'classdef = 3;\n', 'classdef = 3;'
    'zqword', 'function\n', 'the word function alone'
    'zqnoend', 'classdef zqnoend\nproperties\nA = 1\nend\n', 'a classdef without its end'
    'zqmixed', 'function r = zqmixed()\nr = 1;\n', 'a function without its end'};
for i = 1:size(files, 1), spill(R, [files{i, 1} '.m'], files{i, 2}); end
addpath(R); rehash;
for i = 1:size(files, 1), kind(files{i, 1}, files{i, 3}); end

title('7. three dots above the declaration, and a local function with the name of the file');
R = fullfile(work, 'c7');
files = {'zqdots', '... A header.\nfunction r = zqdots()\n%% ZQDOTS A function.\nr = 7;\nend\n', 'a line of three dots, then a function'
    'zqdotc', '... A header.\nclassdef zqdotc\n%% ZQDOTC A class.\nend\n', 'a line of three dots, then a class'
    'zqdotx', '... A header.\ndisp(''ran'')\n', 'a line of three dots, then other code'
    'zqsame', 'function r = zqsame()\n%% ZQSAME Help inside the function.\nr = 7;\nend\ndisp(1)\n', 'the first function has the name of the file, then code'
    'zqsecond', [top 'function r = zqsecond()\n%% ZQSECOND Help inside the second.\nr = 8;\nend\ndisp(1)\n'], 'the second function has the name of the file, then code'
    'zqlast', 'disp(1)\nfunction r = zqlast()\n%% ZQLAST Help inside the function.\nr = 7;\nend\n', 'code, then a function with the name of the file'};
for i = 1:size(files, 1), spill(R, [files{i, 1} '.m'], files{i, 2}); end
addpath(R); rehash;
for i = 1:size(files, 1), kind(files{i, 1}, files{i, 3}); end
end

function kind(name, words)
% Print what MATLAB does with one file of the path.
fprintf('%s: %s\n', name, words);
say('nargin', attempt(@() nargin(name)));
say('as a command', attempt(@() evalc(name)));
say('r = f()', attempt(@() feval(name)));
say('help', oneline(help(name)));
end

function r = attempt(call)
% Return the result as one line, or the identifier of the error.
try
    r = call();
    if isempty(r), r = '(nothing printed)'; end
    r = oneline(r);
catch e
    r = ['[' e.identifier ']'];
end
end

function r = started(folder, code)
% Return what a new MATLAB prints that starts in the folder.
here = cd(folder); back = onCleanup(@() cd(here));
[~, r] = system(['"' fullfile(matlabroot, 'bin', 'matlab') '" -batch "' code '"']);
r = oneline(r);
end

function r = oneline(value)
r = char(string(value));
r = strjoin(strtrim(splitlines(strtrim(r)))', ' / ');
if isempty(r), r = '(none)'; end
end

function r = tidy(file, root)
r = strrep(strrep(file, [root filesep], ''), '\', '/');
end

function say(what, value)
fprintf('    %s -> %s\n', what, oneline(value));
end

function title(text)
fprintf('\n## %s\n', text);
end

function spill(root, name, text)
file = fullfile(root, name);
folder = fileparts(file);
if ~isfolder(folder), mkdir(folder); end
f = fopen(file, 'w'); fwrite(f, sprintf(text)); fclose(f);
end

function restore(start, oldPath)
cd(start); path(oldPath);
end
