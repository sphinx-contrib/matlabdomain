function release_claims(work)
%RELEASE_CLAIMS Run the claims about MATLAB that depend on the release.
%   release_claims(WORK) builds small examples in the new folder WORK and
%   prints what MATLAB does with each. Run it on a new release and compare the
%   output with the one recorded in matlab-checks-10.md:
%
%   matlab -batch "cd('<this folder>'); release_claims('<new folder>')"
%
%   Made for ticket 19 of the 1.0 open issues. mlapp_naming_rules.m is the same
%   for apps.

if isfolder(work), error('zq:work', '%s exists: give a new folder', work); end
mkdir(work);
start = pwd; oldPath = path;
feature('hotlinks', 'off'); warning('off', 'backtrace');
try
    claims(work);
catch e
    restore(start, oldPath); rethrow(e);
end
restore(start, oldPath);
end

function claims(work)
fprintf('MATLAB %s, namelengthmax %d\n', version, namelengthmax);

title('1. a class folder against a file of the same name; path: a, b, lib; current folder: cur');
R = fullfile(work, 'c1');
spill(R, 'a/zqfc.m', 'function r = zqfc()\nr = ''function in a'';\nend\n');
spill(R, 'a/zqsc.m', 'disp(''script in a'')\n');
spill(R, 'a/zqcc.m', 'classdef zqcc\nproperties\nwhere = ''class file in a''\nend\nend\n');
spill(R, 'cur/zqcw.m', 'function r = zqcw()\nr = ''function in cur'';\nend\n');
for n = {'zqfc', 'zqsc', 'zqcc', 'zqcw', 'zqone'}
    spill(R, sprintf('b/@%s/%s.m', n{1}, n{1}), ...
        ['classdef ' n{1} '\nproperties\nwhere = ''class folder in b''\nend\nend\n']);
end
spill(R, 'b/zqone.m', 'function r = zqone()\nr = ''function in b'';\nend\n');
use(R, {'a', 'b', 'lib'}, 'cur');
for n = {'zqfc', 'zqcw', 'zqone', 'zqcc'}
    say([n{1} '() in code'], calls(R, ['r = ' n{1} '();']));
    all1(R, n{1});
end
say('zqsc in code', calls(R, 'zqsc'));
all1(R, 'zqsc');

title('2. a file in a plain subfolder of a class folder');
R = fullfile(work, 'c2');
spill(R, 'p/@ZqC/ZqC.m', ['classdef ZqC\nmethods\nfunction r = callFun(o)\nr = zqsubf();\nend\n' ...
    'function callScript(o)\nzqsubs\nend\nend\nend\n']);
spill(R, 'p/@ZqC/sub/zqsubf.m', 'function r = zqsubf()\nr = ''function in sub'';\nend\n');
spill(R, 'p/@ZqC/sub/zqsubs.m', 'disp(''script in sub'')\n');
spill(R, 'p/@ZqC/sub/ZqSubC.m', 'classdef ZqSubC\nend\n');
spill(R, 'p/@ZqC/sub/zqviapriv.m', 'function r = zqviapriv()\nr = zqpriv();\nend\n');
spill(R, 'p/@ZqC/sub/private/zqpriv.m', 'function r = zqpriv()\nr = ''private function below sub'';\nend\n');
spill(R, 'p/plain/zqplain.m', 'function r = zqplain()\nr = ''function in a plain folder'';\nend\n');
mkdir(fullfile(R, 'cur'));
setups = {'p on the path', {'p', 'lib'}, 'cur'
          'p and @ZqC/sub on the path', {'p', 'p/@ZqC/sub', 'p/plain', 'lib'}, 'cur'
          'p on the path, @ZqC/sub the current folder', {'p', 'lib'}, 'p/@ZqC/sub'};
for i = 1:size(setups, 1)
    fprintf('-- %s\n', setups{i, 1});
    use(R, setups{i, 2}, setups{i, 3});
    say('@ZqC/sub is in path', any(strcmp(strsplit(path, pathsep), fullfile(R, 'p/@ZqC/sub'))));
    say('zqsubf() in code', calls(R, 'r = zqsubf();'));
    say('zqsubs in code', calls(R, 'zqsubs'));
    say('ZqSubC() in code', calls(R, 'r = ZqSubC();'));
    say('zqviapriv() in code', calls(R, 'r = zqviapriv();'));
    say('callFun(ZqC)', calls(R, 'r = callFun(ZqC());'));
    say('callScript(ZqC)', calls(R, 'callScript(ZqC());'));
    say('which zqsubf', tidy(which('zqsubf'), R));
    say('which zqsubs', tidy(which('zqsubs'), R));
    if i == 2, say('zqplain() in code (control)', calls(R, 'r = zqplain();')); end
end

title('3. local functions first, code after them');
R = fullfile(work, 'c3');
spill(R, 'p/zqlfirst.m', 'function r = zqhelper()\nr = 7;\nend\n\ndisp(zqhelper())\n');
use(R, {'p', 'lib'}, 'p');
say('zqlfirst', calls(R, 'zqlfirst'));
say('nargin(''zqlfirst'')', attempt(@() nargin('zqlfirst')));
say('r = zqlfirst()', calls(R, 'r = zqlfirst();'));

title('4. long names, and the keywords');
R = fullfile(work, 'c4');
% Each length has a letter of its own: MATLAB cuts a name that is too long, and
% the cut name must not be the name of another file here.
for n = [63 64 200]
    name = long(n);
    spill(R, ['p/' name '.m'], 'function r = f()\nr = ''ran'';\nend\n');
    spill(R, ['p/+n' name(2:end) '/zqin.m'], 'function r = zqin()\nr = ''ran'';\nend\n');
end
use(R, {'p', 'lib'}, 'p');
for n = [63 64 200]
    name = long(n);
    say(sprintf('file of %d characters', n), calls(R, ['r = ' name '();']));
    say(sprintf('+ folder of %d characters', n), calls(R, ['r = n' name(2:end) '.zqin();']));
end
say('iskeyword', strjoin(iskeyword()', ' '));

title('6. the signature help shows');
R = fullfile(work, 'c6');
args = ['    arguments\n        x (1,:) double {mustBePositive} = 1 %% The input.\n' ...
    '        opts.Name (1,1) string = "a" %% A name.\n    end\n    r = x;\nend\n'];
spill(R, 'p/zqnohelp.m', 'function [total, count] = zqnohelp(x, y)\ntotal = x; count = y;\nend\n');
spill(R, 'p/zqargs.m', ['function r = zqargs(x, opts)\n' args]);
spill(R, 'p/zqargshelp.m', ['function r = zqargshelp(x, opts)\n%% ZQARGSHELP Has help.\n' args]);
use(R, {'p', 'lib'}, 'p');
for n = {'zqnohelp', 'zqargs', 'zqargshelp'}, helpOf(n{1}); end

title('7. which block is the help, and the encoding');
R = fullfile(work, 'c7');
spill(R, 'p/@ZqDial/ZqDial.m', 'classdef ZqDial\nmethods\nfunction o = ZqDial()\nend\nend\nend\n');
spill(R, 'p/@ZqDial/turn.m', '%% BEFORE block of turn\nfunction turn(o)\n%% AFTER block of turn\nend\n');
spill(R, 'p/@ZqDial/spin.m', 'function spin(o)\n%% AFTER only, spin\nend\n');
spill(R, 'p/@ZqDial/push.m', '%% BEFORE only, push\nfunction push(o)\nend\n');
spill(R, 'p/zqff.m', '%% BEFORE block of ff\nfunction zqff()\n%% AFTER block of ff\nend\n');
spill(R, 'p/zqgg.m', '%% BEFORE only, gg\nfunction zqgg()\nend\n');
spill(R, 'p/ZqKnob.m', ['classdef ZqKnob\nmethods\n%% BEFORE block of twist\nfunction twist(o)\n' ...
    '%% AFTER block of twist\nend\n\n%% BEFORE only, pull\nfunction pull(o)\nend\nend\nend\n']);
bytes(R, 'p/zqlat.m', [uint8('% Caf') 233 uint8(sprintf(' in latin-1.\nx = 1;\n'))]);
bytes(R, 'p/zqutf.m', [uint8('% Caf') 195 169 uint8(sprintf(' in UTF-8.\nx = 1;\n'))]);
use(R, {'p', 'lib'}, 'p');
for n = {'ZqDial.turn', 'ZqDial.spin', 'ZqDial.push', 'zqff', 'zqgg', 'ZqKnob.twist', 'ZqKnob.pull'}
    helpOf(n{1});
end
say('DefaultCharacterSet', feature('DefaultCharacterSet'));
for n = {'zqlat', 'zqutf'}
    text = char(help(n{1}));
    say(['help ' n{1} ', the codes above 127'], mat2str(double(text(text > 127))));
end
end

function name = long(n)
name = ['zq' repmat(char('a' + mod(n, 26)), 1, n - 2)];
end

function title(text)
fprintf('\n## %s\n', text);
end

function say(what, value)
if islogical(value) || isnumeric(value), value = num2str(value); end
if isempty(value), value = '(nothing)'; end
fprintf('%-42s -> %s\n', what, value);
end

function use(root, folders, current)
if ~isfolder(fullfile(root, 'lib')), mkdir(fullfile(root, 'lib')); end
cd(root);
evalin('base', 'clear classes');
path(pathdef);
full = cellfun(@(f) fullfile(root, f), folders, 'UniformOutput', false);
lastwarn('');
addpath(full{:});
[text, id] = lastwarn;
if ~isempty(text), say('addpath warns', [id ' ' tidy(text, root)]); end
cd(fullfile(root, current));
rehash
end

function s = calls(root, code)
% The code stands in a function file of its own in lib, so it is parsed as code.
persistent n
if isempty(n), n = 0; end
n = n + 1;
caller = sprintf('zqcaller%d', n);
if startsWith(code, 'r = ')
    body = sprintf('function r = %s()\n%s\nend\n', caller, code);
else
    body = sprintf('function %s()\n%s\nend\n', caller, code);
end
f = fopen(fullfile(root, 'lib', [caller '.m']), 'w'); fwrite(f, body, 'char'); fclose(f);
rehash
lastwarn('');
if startsWith(code, 'r = ')
    [~, s] = evalc('attempt(@() feval(caller))');
else
    s = attempt(@() evalc(caller));
    s = strtrim(regexprep(s, {'\[.?Warning:.*?\]', '[\x08\s]+'}, {'', ' '}));
end
[~, id] = lastwarn;
if ~isempty(id), s = [s ' | warning ' id]; end
s = strrep(s, [root filesep], '');
end

function s = attempt(f)
try
    v = f();
    if isobject(v)
        s = ['object of class ' class(v)];
        if isprop(v, 'where'), s = [s ', ' v.where]; end
    elseif ischar(v)
        s = v;
    else
        s = mat2str(v);
    end
catch e
    s = ['ERROR ' e.identifier ': ' regexprep(e.message, '\s+', ' ')];
end
end

function all1(root, name)
[~, hits] = evalc('which(name, ''-all'')');
hits = cellfun(@(p) tidy(p, root), cellstr(hits), 'UniformOutput', false);
say(['which -all ' name], strjoin(hits, ' ; '));
end

function helpOf(name)
text = regexprep(char(help(name)), '<[^>]*>', '');
fprintf('help %s\n%s\n', name, regexprep(strtrim(text), '\n\s*\n', '\n'));
end

function s = tidy(p, root)
s = regexprep(strrep(char(p), [root filesep], ''), '\s+', ' ');
end

function spill(root, file, text)
bytes(root, file, uint8(sprintf(text)));
end

function bytes(root, file, data)
file = fullfile(root, file);
if ~isfolder(fileparts(file)), mkdir(fileparts(file)); end
f = fopen(file, 'w'); fwrite(f, data, 'uint8'); fclose(f);
end

function restore(folder, oldPath)
cd(folder); path(oldPath);
end
