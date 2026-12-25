function search_path(work)
%SEARCH_PATH Run what the search path and the current folder choose.
%   search_path(WORK) builds small examples in the new folder WORK and prints
%   which file each name reaches, what addpath takes, and the order of the
%   folders of genpath and of a project.
%
%   matlab -batch "cd('<this folder>'); search_path('<new folder>')"
fprintf('version %s\n', version);
mkdir(work);
work = char(java.io.File(work).getCanonicalPath());
old = path;
start = pwd;
back = onCleanup(@() leave(old, start));

%% 1. The order
fprintf('\n## 1. private folder, current folder, addpath, path, addpath -end\n');
one = @(varargin) fullfile(work, 'order', varargin{:});
spill(one('main', 'zqcaller.m'), 'function r = zqcaller()', 'r = zqwho();', 'end');
spill(one('main2', 'zqcaller2.m'), 'function r = zqcaller2()', 'r = zqwho();', 'end');
fun(one('main', 'private'), 'zqwho', 'the private folder of the caller');
for k = {'cur', 'top', 'p1', 'p2', 'bottom', 'main2'}
    fun(one(k{1}), 'zqwho', k{1});
end
addpath(one('main'), one('main2'), one('p1'), one('p2'));
rmpath(one('main2'));
delete(one('main2', 'zqwho.m'));
addpath(one('main2'));
cd(one('cur'));
show('current folder cur, path p1, p2: from a file with a private folder', @() zqcaller());
show('current folder cur, path p1, p2: from a file without one', @() zqcaller2());
cd(work);
show('path p1, p2', @() zqcaller2());
addpath(one('bottom'), '-end');
addpath(one('top'));
show('then addpath(top) and addpath(bottom, "-end")', @() zqcaller2());
cd(one('cur'));
show('the same, with the current folder cur', @() zqcaller2());
cd(work);
rmpath(one('top'), one('p1'), one('p2'));
show('only bottom left', @() zqcaller2());
addpath(one('p1'), one('p2'));
addpath(one('p1'), '-end');
show('path p1, p2, then addpath(p1, "-end")', @() zqcaller2());
addpath(one('p1'));
show('then addpath(p1)', @() zqcaller2());
spill(one('p2', 'zqown.m'), 'function r = zqown()', 'r = zqwho();', 'end');
show('path p1, p2: from a file of p2', @() zqown());
path(old);

%% 2. A namespace over two folders
fprintf('\n## 2. a namespace over two folders\n');
two = @(varargin) fullfile(work, 'spaces', varargin{:});
for k = {'a', 'b', 'cur'}
    fun(two(k{1}, '+zqpkg'), 'both', k{1});
end
fun(two('a', '+zqpkg'), 'onlya', 'a');
fun(two('b', '+zqpkg'), 'onlyb', 'b');
addpath(two('a'), two('b'));
show('path a, b: zqpkg.both', @() zqpkg.both());
show('path a, b: zqpkg.onlya', @() zqpkg.onlya());
show('path a, b: zqpkg.onlyb', @() zqpkg.onlyb());
% A namespace that no call has reached yet: MATLAB keeps what a name reached.
fun(two('a', '+zqpkh'), 'both', 'a');
fun(two('b', '+zqpkh'), 'both', 'b');
addpath(two('b'));
show('path b, a: zqpkh.both', @() zqpkh.both());
cd(two('cur'));
show('current folder cur: zqpkg.both', @() zqpkg.both());
show('current folder cur: zqpkg.onlya', @() zqpkg.onlya());
cd(work);
path(old);

%% 3. What addpath takes
fprintf('\n## 3. what addpath takes\n');
three = @(varargin) fullfile(work, 'taken', varargin{:});
fun(three('+zqns', 'plain'), 'zqinplain', '+zqns/plain');
fun(three('private', 'sub'), 'zqprivsub', 'private/sub');
fun(three('@zqC', 'sub'), 'zqclssub', '@zqC/sub');
spill(three('@zqC', 'zqC.m'), 'classdef zqC', 'end');
mkdir(three('+zqns', 'private'));
mkdir(three('resources'));
for k = {'+zqns', '@zqC', 'private', '+zqns/private', 'resources', 'missing', ...
        '+zqns/plain', 'private/sub', '@zqC/sub'}
    folder = three(strrep(k{1}, '/', filesep));
    lastwarn('');
    evalc('addpath(folder)');
    [~, id] = lastwarn;
    on = any(strcmp(strsplit(path, pathsep), folder));
    if on, taken = 'on the path'; else, taken = ['left out, ' id]; end
    fprintf('%-14s -> %s\n', k{1}, taken);
end
show('zqinplain()', @() zqinplain());
show('zqprivsub()', @() zqprivsub());
show('zqclssub()', @() zqclssub());
path(old);

%% 4. run and runtests off the path
fprintf('\n## 4. a file in a folder off the path\n');
four = @(varargin) fullfile(work, 'off', varargin{:});
fun(four('ex'), 'zqhelp', 'ex');
spill(four('ex', 'zqdemo.m'), 'fprintf(''%-60s -> %s\n'', ''run ex/zqdemo.m, which calls zqhelp'', zqhelp());');
spill(four('tests', 'zqOffTest.m'), 'classdef zqOffTest < matlab.unittest.TestCase', ...
    'methods (Test)', 'function t(~)', ...
    '[~, n] = fileparts(pwd);', ...
    'fprintf(''%-60s -> %s\n'', ''runtests tests/zqOffTest.m: the current folder'', n);', ...
    'end', 'end', 'end');
run(four('ex', 'zqdemo.m'));
said = evalc('runtests(four(''tests'', ''zqOffTest.m''));');
fprintf('%s\n', regexp(said, 'runtests tests[^\r\n]*', 'match', 'once'));
fprintf('%-60s -> %d\n', 'tests on the path afterwards', contains(path, four('tests')));
cd(work);

%% 5. The order of a project
fprintf('\n## 5. the folders of a project, in the order of the path\n');
folders = {'zeta', 'Alpha', 'beta', 'Alpha/sub', '_under', 'Alpha-x', 'Alpha.d', 'AlphaZ', 'Alpha b'};
for k = {'toml', 'prj'}
    for f = folders
        fun(fullfile(work, k{1}, strrep(f{1}, '/', filesep)), 'zqin', f{1});
    end
end
fprintf('added:       %s\n', strjoin(folders, ' | '));
if isMATLABReleaseOlderThan('R2026b')
    fprintf('matlab.toml: not run in this release\n');
else
    list = sprintf('    "%s",\n', folders{:});
    spill(fullfile(work, 'toml', 'matlab.toml'), 'name = "zq"', '', '[folders]', 'path = [', list, ']');
    project = openProject(fullfile(work, 'toml'));
    fprintf('matlab.toml: %s\n', below(fullfile(work, 'toml')));
    close(project);
    path(old);
end
project = matlab.project.createProject('Folder', fullfile(work, 'prj'), 'Name', 'zq');
for f = [folders {''}]
    addPath(project, fullfile(work, 'prj', strrep(f{1}, '/', filesep)));
end
close(project);
path(old);
project = openProject(fullfile(work, 'prj'));
fprintf('.prj:        %s\n', below(fullfile(work, 'prj')));
close(project);
path(old);
cd(work);

%% 6. genpath
fprintf('\n## 6. genpath\n');
made = {'b', 'B', 'a', 'a/c', 'a/C', '_x', 'a_b', 'a1', 'a b', 'a-b', 'Z', '.hidden', ...
    '+p/plain', '@c/sub', 'private/sub', 'resources/sub'};
for f = made
    mkdir(fullfile(work, 'gen', strrep(f{1}, '/', filesep)));
end
fprintf('made:    %s\n', strjoin(made, ' | '));
found = strsplit(genpath(fullfile(work, 'gen')), pathsep);
found = strrep(strrep(found(~cellfun(@isempty, found)), fullfile(work, 'gen'), ''), filesep, '/');
fprintf('genpath: %s\n', strjoin(strcat(found, '/'), ' | '));

%% 7. A file of another kind in an earlier folder
fprintf('\n## 7. a file of another kind in a, and a .m file in b\n');
seven = @(varargin) fullfile(work, 'kinds', varargin{:});
kinds = {'p', 'mlx', mexext, 'slx'};
for k = 1:numel(kinds)
    name = sprintf('zqkind%d', k);
    fun(seven('b'), name, 'b');
    if strcmp(kinds{k}, 'p')
        fun(seven('src'), name, 'a');
        mkdir(seven('a'));
        cd(seven('a'));
        pcode(seven('src', [name '.m']));
        cd(work);
    elseif strcmp(kinds{k}, 'mlx')
        % which reads a live script, so a placeholder does not do.
        fun(seven('src'), name, 'a');
        matlab.internal.liveeditor.openAndSave(seven('src', [name '.m']), seven('a', [name '.mlx']));
    else
        spill(seven('a', [name '.' kinds{k}]), 'a placeholder');
    end
end
addpath(seven('a'), seven('b'));
for k = 1:numel(kinds)
    files = which(sprintf('zqkind%d', k), '-all');
    fprintf('a/f.%-6s and b/f.m: which -all -> %s\n', kinds{k}, ...
        strjoin(strrep(strrep(files, [seven() filesep], ''), filesep, '/')', ' ; '));
end
end

function leave(old, start)
path(old);
cd(start);
end

function text = below(root)
% The folders of the path below ROOT, in order.
all = strsplit(path, pathsep);
all = all(strcmp(all, root) | startsWith(all, [root filesep]));
text = strjoin(strcat(strrep(strrep(all, root, ''), filesep, '/'), '/'), ' | ');
end

function fun(folder, name, text)
spill(fullfile(folder, [name '.m']), sprintf('function r = %s()', name), sprintf('r = ''%s'';', text), 'end');
end

function spill(name, varargin)
if ~isfolder(fileparts(name)), mkdir(fileparts(name)); end
id = fopen(name, 'w');
fprintf(id, '%s\n', varargin{:});
fclose(id);
end

function show(title, call)
rehash;
try
    text = call();
catch e
    text = ['ERROR ' e.identifier];
end
fprintf('%-66s -> %s\n', title, text);
end
