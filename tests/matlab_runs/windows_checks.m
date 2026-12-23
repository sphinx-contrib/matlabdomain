function windows_checks(out)
%WINDOWS_CHECKS Record what MATLAB does on Windows, where it may differ.
%   windows_checks(OUT) builds small examples in a temporary folder, asks
%   MATLAB about each and writes the record to the new Markdown file OUT:
%
%   1. the encoding MATLAB reads a code file in that is not valid UTF-8;
%   2. the order of the folders that genpath gives;
%   3. what letter case does: a folder of the path and the name of a file,
%      each written in another case than on disk.
%
%   matlab -batch "cd('<this folder>'); windows_checks('windows-R2026b.md')"
%
%   It takes well under a minute, changes no setting of MATLAB and removes the
%   temporary folder. The record holds no path outside that folder: the script
%   stops without writing it when it finds one, or the name of the user or of
%   the computer, and says which. It runs on Linux and macOS too, to compare.

if isfile(out), error('zq:out', '%s exists: give a new file', out); end
top = tempname;
work = fullfile(top, 'zqroot');  % tidy() cuts a path after this name
mkdir(work);
tidy('', work);
start = pwd; oldPath = path; oldWarning = warning;
done = onCleanup(@() restore(start, oldPath, oldWarning, top));
feature('hotlinks', 'off'); warning('off', 'backtrace');
if ~startsWith(out, {'/', '\'}) && ~contains(out, ':'), out = fullfile(start, out); end

record('');
note('# MATLAB on %s: encoding, `genpath` and letter case', computer);
note('');
note('Written on %s by [windows_checks.m](windows_checks.m).', char(datetime('now', 'Format', 'yyyy-MM-dd')));
note('Paths are relative to the example''s folder and written with `/`.');
note('"In code" is a call in a function file of its own.');
note('');
note('```');
say('version', version);
say('computer', computer);
say('system', systemName());
encodings(work);
folderOrder(work);
letterCase(work);
note('```');

text = record();
leak = private(text);
if ~isempty(leak)
    error('zq:private', 'Nothing was written: the record holds %s. It is printed above.', leak);
end
f = fopen(out, 'w', 'n', 'UTF-8'); fwrite(f, text, 'char'); fclose(f);
end

function leak = private(text)
% What a public record must not hold, in words; '' when it holds none of it.
leak = '';
if ~isempty(regexp(text, 'zqroot|~\d', 'once')) || contains(text, strrep(tempdir, '\', '/'))
    leak = 'a path of the temporary folder';
end
for name = {'USERNAME', 'USER', 'USERPROFILE', 'HOME', 'COMPUTERNAME'}
    value = strrep(getenv(name{1}), '\', '/');
    word = ['(?<!\w)' regexptranslate('escape', value) '(?!\w)'];
    if numel(value) > 2 && ~isempty(regexpi(text, word, 'once'))
        leak = ['the value of ' name{1}];
    end
end
end

% --- 1. The encoding ----------------------------------------------------------

function encodings(work)
title('1. The encoding of a code file');
R = fullfile(work, 'c1');
say('DefaultCharacterSet', feature('DefaultCharacterSet'));
locale = feature('locale');
say('locale: ctype, encoding', [locale.ctype ', ' locale.encoding]);
if ispc
    key = 'SYSTEM\CurrentControlSet\Control\Nls\CodePage';
    acp = winqueryreg('HKEY_LOCAL_MACHINE', key, 'ACP');
    say('ANSI code page of Windows (ACP)', acp);
    if strcmp(acp, '1252')
        note('With this code page the run cannot tell "the ANSI code page" from');
        note('"always windows-1252": that needs a system with another one.');
    end
end
note('Each file has the bytes in its help line and in a text of its code; the');
note('numbers are the codes above 127 that MATLAB reads there.');
bom = [239 187 191];
filler = uint8(repmat(sprintf('%% %s\n', repmat('x', 1, 76)), 1, 2000));
cases = {
    % name, what it holds, the bytes, bytes before the file, bytes after the help
    'zqlat',     'E9: e acute in 1252 and in 8859-1',         233,         [],  []
    'zqeuro',    '80: euro in 1252, a control in 8859-1',     128,         [],  []
    'zqquote',   '93 94: quotes in 1252, controls in 8859-1', [147 148],   [],  []
    'zqboth',    '93 94 E9: quotes, and a letter from C0 up', [147 148 233], [], []
    'zqcapital', '80 20 C0: euro, and a letter from C0 up',   [128 32 192], [], []
    'zqsign',    '93 20 A9: a quote, and a sign below C0',    [147 32 169], [], []
    'zqhelpboth','93 94 E9 only in the help',                 [147 148 233], [], []
    'zqcodeboth','93 94 E9 only in the code',                 [147 148 233], [], []
    'zqnone',    '81: not in 1252, a control in 8859-1',      129,         [],  []
    'zqutf',     'C3 A9: valid UTF-8',                        [195 169],   [],  []
    'zqmixed',   'C3 A9 and E9: not valid UTF-8 as a whole',  [195 169 32 233], [], []
    'zqbom',     'a UTF-8 mark, then C3 A9',                  [195 169],   bom, []
    'zqbombad',  'a UTF-8 mark, then E9',                     233,         bom, []
    'zqlate',    'E9 only after 150 kB of ASCII',             [],          [],  filler
    };
for i = 1:size(cases, 1)
    [name, ~, data, before, after] = cases{i, :};
    inCode = data;
    if isempty(inCode), inCode = 233; end
    if startsWith(name, 'zqhelp'), inCode = 'x'; end
    if startsWith(name, 'zqcode'), data = 'x'; end
    bytes(R, ['p/' name '.m'], [uint8(before) uint8(sprintf('function r = %s()\n%% Help ', name)) ...
        uint8(data) uint8(sprintf('.\n\n')) after uint8('r = ''') uint8(inCode) uint8(sprintf(''';\nend\n'))]);
end
use(R, {'p'}, 'p');
for i = 1:size(cases, 1)
    name = cases{i, 1};
    note('%s (%s)', name, cases{i, 2});
    say('  help', codes(@() help(name)));
    say('  in the code', codes(@() feval(name)));
end
end

function s = codes(f)
try
    text = double(char(f()));
    s = mat2str(text(text > 127));
catch e
    s = failed(e);
end
end

% --- 2. The order of genpath ---------------------------------------------------

function folderOrder(work)
title('2. The order of genpath');
R = fullfile(work, 'c2');
% Made in an order that is neither the one by character code nor the one
% without regard to case. No two names differ only by case.
names = {'b', 'C', 'a', 'Z', '_u', '10', '2', '-d', 'a-b', 'a b', 'a.b', 'a_b', 'aB', ...
    [char(233) 'z'], 'ez', '.hidden', 'a/Y', 'a/x', 'a/x/deep', 'C/k', 'C/J', ...
    'private', 'private/sub', '@zqc', '@zqc/sub', '+zqn', '+zqn/sub', 'resources', 'resources/sub'};
for n = names, mkdir(fullfile(R, n{1})); end
listed = strsplit(genpath(R), pathsep);
listed = cellfun(@(p) tidy(p), listed(~cellfun(@isempty, listed)), 'UniformOutput', false);
note('made:    %s', strjoin(names, ' | '));
note('genpath: %s', strjoin(listed, ' | '));
note('Left out: %s', strjoin(setdiff(names, listed, 'stable'), ' | '));
flat = listed(~contains(listed, '/') & ~strcmp(listed, '.'));
say('top folders are in order of character code', isequal(flat, sort(flat)));
[~, order] = sort(lower(flat));
say('  in that order after lower()', isequal(flat, flat(order)));
[~, order] = sort(upper(flat));
say('  in that order after upper()', isequal(flat, flat(order)));
found = dir(R);
found = {found([found.isdir]).name};
found = found(~ismember(found, {'.', '..'}));
say('  in the order of dir()', isequal(flat, found(ismember(found, flat))));
say('each folder is followed by its subfolders', followed(listed));
end

function yes = followed(listed)
yes = true;
for i = 1:numel(listed)
    below = find(startsWith(listed, [listed{i} '/']));
    yes = yes && isequal(below, i + (1:numel(below)));
end
end

% --- 3. Letter case ------------------------------------------------------------

function letterCase(work)
title('3. Letter case');
R = fullfile(work, 'c3');
func = @(name, says) sprintf('function r = %s()\n%% Help of %s.\nr = ''%s'';\nend\n', name, says, says);
spill(R, 'CaseDir/zqincase.m', func('zqincase', 'CaseDir/zqincase.m'));
spill(R, 'p/zqlower.m', func('zqlower', 'zqlower.m'));
spill(R, 'p/ZqUpper.m', func('ZqUpper', 'ZqUpper.m'));
spill(R, 'p/ZqClass.m', sprintf('classdef ZqClass\nend\n'));
spill(R, 'p/@ZqFolder/ZqFolder.m', sprintf('classdef ZqFolder\nend\n'));
spill(R, 'p/+zqspace/f.m', func('f', '+zqspace/f.m'));
spill(R, 'p/private/zqpriv.m', func('zqpriv', 'private/zqpriv.m'));
spill(R, 'p/zqcallpriv.m', sprintf('function r = zqcallpriv()\nr = ZqPriv();\nend\n'));
spill(R, 'a/zqtwin.m', func('zqtwin', 'a/zqtwin.m'));
spill(R, 'b/ZqTwin.m', func('ZqTwin', 'b/ZqTwin.m'));
say('the file system folds case', isfolder(fullfile(R, 'CASEDIR')));

note('');
note('A folder of the path; on disk it is CaseDir.');
setups = {
    'addpath CaseDir',            {'CaseDir'},            'cur'
    'addpath CASEDIR',            {'CASEDIR'},            'cur'
    'addpath CaseDir, CASEDIR',   {'CaseDir', 'CASEDIR'}, 'cur'
    'cd CASEDIR',                 {},                     'CASEDIR'
    };
mkdir(fullfile(R, 'cur'));
for i = 1:size(setups, 1)
    note('-- %s', setups{i, 1});
    if strcmp(setups{i, 3}, 'CASEDIR') && ~isfolder(fullfile(R, 'CASEDIR'))
        note('no such folder'); continue
    end
    use(R, setups{i, 2}, setups{i, 3});
    entries = strsplit(path, pathsep);
    entries = entries(contains(entries, 'casedir', 'IgnoreCase', true));
    say('in path', strjoin(cellfun(@(p) tidy(p), entries, 'UniformOutput', false), ' ; '));
    say('pwd', tidy(pwd));
    say('zqincase() in code', calls(R, 'zqincase()'));
    say('which zqincase', tidy(which('zqincase')));
    say('which -all zqincase', all1('zqincase'));
end

note('');
note('The name of a file; p is on the path.');
use(R, {'p'}, 'cur');
for name = {'zqlower', 'ZqLower', 'ZqUpper', 'zqupper', 'ZqClass', 'zqclass', 'ZqFolder', 'zqfolder'}
    say([name{1} '() in code'], calls(R, [name{1} '()']));
    say(['  exist, which ' name{1}], sprintf('%d, %s', exist(name{1}), tidy(which(name{1}))));
end
say('zqspace.f() in code', calls(R, 'zqspace.f()'));
say('ZqSpace.f() in code', calls(R, 'ZqSpace.f()'));
say('zqspace.F() in code', calls(R, 'zqspace.F()'));
say('ZqPriv() from p, on disk private/zqpriv.m', calls(R, 'zqcallpriv()'));
say('help ZQLOWER', helpOf('ZQLOWER'));

note('');
note('Two files whose names differ only by case, in two folders of the path.');
for order = {{'a', 'b'}, {'b', 'a'}}
    note('-- path: %s', strjoin(order{1}, ', '));
    use(R, order{1}, 'cur');
    for name = {'zqtwin', 'ZqTwin', 'ZQTWIN'}
        say([name{1} '() in code'], calls(R, [name{1} '()']));
        say(['  which -all ' name{1}], all1(name{1}));
    end
end
end

% --- The record ----------------------------------------------------------------

function text = record(line)
% Without an argument, the record so far; with '', start a new one.
persistent all
if nargin == 1
    if isempty(line), all = ''; else, all = [all line]; end
end
text = all;
end

function note(form, varargin)
line = sprintf(form, varargin{:});
fprintf('%s\n', line);
record([line newline]);
end

function title(text)
note('```'); note(''); note('## %s', text); note(''); note('```');
end

function say(what, value)
if islogical(value)
    words = {'no', 'yes'}; value = words{value + 1};
elseif isnumeric(value)
    value = num2str(value);
end
if isempty(value), value = '(nothing)'; end
note('%-44s -> %s', what, value);
end

% --- Asking MATLAB --------------------------------------------------------------

function use(root, folders, current)
% The path is MATLAB's own, lib and the folders, in their order.
if ~isfolder(fullfile(root, 'lib')), mkdir(fullfile(root, 'lib')); end
cd(root);
path(pathdef);
addpath(fullfile(root, 'lib'));
lastwarn('');
full = cellfun(@(f) fullfile(root, f), folders, 'UniformOutput', false);
if ~isempty(full), addpath(full{:}); end
[text, id] = lastwarn;
if ~isempty(text), say('addpath warns', [id ' ' tidy(text)]); end
cd(fullfile(root, current));
clear functions %#ok<CLFUNC> so that no file of the last path stays loaded
rehash
end

function s = calls(root, call)
% The call stands in a function file of its own in lib, so it is parsed as code.
persistent n
if isempty(n), n = 0; end
n = n + 1;
caller = sprintf('zqcaller%d', n);
bytes(root, ['lib/' caller '.m'], uint8(sprintf('function r = %s()\nr = %s;\nend\n', caller, call)));
rehash
lastwarn('');
try
    r = feval(caller);
    if ischar(r), s = r; else, s = ['object of class ' class(r)]; end
catch e
    s = failed(e);
end
[~, id] = lastwarn;
if ~isempty(id), s = [s ' | warning ' id]; end
end

function s = all1(name)
[~, hits] = evalc('which(name, ''-all'')');
s = strjoin(cellfun(@(p) tidy(p), cellstr(hits), 'UniformOutput', false), ' ; ');
end

function s = helpOf(name)
s = strtrim(regexprep(regexprep(char(help(name)), '<[^>]*>', ''), '\s+', ' '));
s = tidy(s);
end

function s = failed(e)
s = ['ERROR ' e.identifier ': ' tidy(regexprep(e.message, '\s+', ' '))];
end

function s = tidy(text, work)
% Cut each path up to the example's folder: a temporary folder names the user.
% The second form is for Windows, which may write it in its long form where
% tempname gave the short one (C:/Users/ABCDEF~1).
persistent root
if nargin == 2, root = strrep(work, '\', '/'); end
s = strrep(char(text), '\', '/');
s = regexprep(s, [regexptranslate('escape', root) '/c\d/?'], '', 'ignorecase');
s = regexprep(s, '(?:[A-Za-z]:)?/[^'';"]*?/zqroot/c\d/?', '', 'ignorecase');
if isempty(s) && ~isempty(text), s = '.'; end
end

function s = systemName()
if ispc, [~, s] = system('ver'); else, [~, s] = system('uname -sr'); end
s = strtrim(regexprep(s, '\s+', ' '));
end

% --- Files ----------------------------------------------------------------------

function spill(root, file, text)
bytes(root, file, uint8(text));
end

function bytes(root, file, data)
file = fullfile(root, file);
if ~isfolder(fileparts(file)), mkdir(fileparts(file)); end
f = fopen(file, 'w'); fwrite(f, data, 'uint8'); fclose(f);
end

function restore(folder, oldPath, oldWarning, top)
cd(folder); path(oldPath); warning(oldWarning);
clear functions %#ok<CLFUNC> Windows does not remove a file that is loaded
rmdir(top, 's');
end
