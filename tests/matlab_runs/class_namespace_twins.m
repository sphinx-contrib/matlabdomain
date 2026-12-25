function class_namespace_twins(work)
%CLASS_NAMESPACE_TWINS Run what a class and a namespace of one name allow.
%   class_namespace_twins(WORK) builds small examples in the new folder WORK
%   and prints which file or member each call reaches. Each call stands in the
%   code of a file of its own.
%
%   matlab -batch "cd('<this folder>'); class_namespace_twins('<new folder>')"
fprintf('version %s\n', version);
if ~isfolder(work), mkdir(work); end
work = char(java.io.File(work).getCanonicalPath());
old = path;
back = onCleanup(@() path(old));
cd(work);

% What each class and each namespace holds. A name that ends in "s" is a static
% method too, in "c" a constant property, in "o" an ordinary method.
one = 'function r = %s(varargin)\n%% %s help of the namespace function.\nr = ''namespace function %s'';\nend\n';
inner = {'f', 'fs', 'fc', 'fq', 'mf', 'sub/g', 'nests/x', 'nestc/x'};
types = {'K', 'Ks', 'Kc', 'sub/K'};
calls = { ...
    'ZqT()', 'ZqT.f()', 'ZqT.K()', 'ZqT.sub.g()', 'ZqT.sub.K()', ...
    'ZqT.m()', 'ZqT.P', ...
    'ZqT.fs()', 'ZqT.Ks()', 'ZqT.nests()', 'ZqT.nests.x()', ...
    'ZqT.fc', 'ZqT.Kc', 'ZqT.nestc', 'ZqT.nestc.x()', ...
    'ZqT.run(ZqT())', 'ZqT.fq(ZqT())', 'run(ZqT())', 'fq(ZqT())'};
objects = {'o.m()', 'o.fs()', 'o.Ks()', 'o.nests()', 'o.fc', 'o.Kc', 'o.nestc', 'o.fq()', 'o.f()'};
bare = {'f()', 'K()', 'sub.g()', 'g()', 'm()'};
all = [calls, strcat('o = ZqT(); r = #', objects), bare];

layouts = { ...
    'both in one folder', {'one'}, 'one/ZqT.m', 'one/+ZqT', ''; ...
    '@ZqT/ZqT.m beside +ZqT/', {'at'}, 'at/@ZqT/ZqT.m', 'at/+ZqT', ''; ...
    'two folders, the class first', {'cls', 'ns'}, 'cls/ZqT.m', 'ns/+ZqT', ''; ...
    'two folders, the namespace first', {'ns', 'cls'}, 'cls/ZqT.m', 'ns/+ZqT', ''; ...
    'in a namespace: +zqa/ZqT.m beside +zqa/+ZqT/', {'deep'}, 'deep/+zqa/ZqT.m', 'deep/+zqa/+ZqT', 'zqa.'};
for k = 1:size(layouts, 1)
    [title, folders, class_file, ns, before] = layouts{k, :};
    fprintf('\n## %s\n', title);
    for name = inner
        n = regexprep(name{1}, '^(\w+)/', '+$1/');
        short = regexprep(n, '.*/', '');
        spill(work, [ns '/' n '.m'], sprintf(one, short, upper(short), n));
    end
    for name = types
        n = regexprep(name{1}, '^(\w+)/', '+$1/');
        short = regexprep(n, '.*/', '');
        spill(work, [ns '/' n '.m'], sprintf('classdef %s\n%% %s help of the class in the namespace.\nend\n', short, upper(short)));
    end
    if strncmp(class_file, 'at/', 3)
        spill(work, 'at/@ZqT/mf.m', sprintf('function r = mf(varargin)\n%% MF help of the method file.\nr = ''method file mf'';\nend\n'));
    end
    code = strrep(all, 'ZqT', [before 'ZqT']);
    text = '';
    for c = 1:numel(code)
        spill(work, sprintf('calls%d/zqout%d.m', k, c), caller(sprintf('zqout%d', c), code{c}));
        spill(work, sprintf('%s/zqin%d.m', ns, c), caller(sprintf('zqin%d', c), code{c}));
        spill(work, sprintf('%s/+sub/zqin%d.m', ns, c), caller(sprintf('zqin%d', c), code{c}));
        text = [text caller(sprintf('zqstat%d', c), code{c})]; %#ok<AGROW>
    end
    spill(work, class_file, the_class(text));
    path(old);
    for f = flip(folders), addpath(fullfile(work, f{1})); end
    addpath(fullfile(work, sprintf('calls%d', k)));
    rehash
    T = [before 'ZqT'];
    fprintf('%-34s | %-30s | %s\n', 'call', 'from a function outside', 'elsewhere, where it differs');
    for c = 1:numel(code)
        outside = tried(sprintf('zqout%d()', c));
        other = '';
        for place = {T, 'in +ZqT/f.m'; [T '.sub'], 'in +ZqT/+sub/g.m'}'
            got = tried(sprintf('%s.zqin%d()', place{1}, c));
            if ~strcmp(got, outside), other = [other sprintf('%s: %s; ', place{2}, got)]; end %#ok<AGROW>
        end
        got = tried(sprintf('%s.zqstat%d()', T, c));
        if ~strcmp(got, outside), other = [other 'in a method: ' got]; end %#ok<AGROW>
        fprintf('%-34s | %-30s | %s\n', strrep(code{c}, 'r = #', ''), outside, other);
    end
    if strncmp(class_file, 'at/', 3)
        shown(work, {'ZqT.mf()', 'ZqT.mf(ZqT())', 'mf(ZqT())'});
    end
    fprintf('\n');
    for name = {'', '.f', '.fs', '.fc', '.fq', '.m', '.P', '.K', '.Ks', '.sub', '.nests', '.sub.g'}
        lines = evalc(['which(''' T name{1} ''', ''-all'')']);
        fprintf('which -all %-10s -> %s\n', [T name{1}], flat(lines, work));
    end
    for name = {'', '.f', '.fs', '/fs', '.fc', '/fc', '.fq', '/fq', '.m', '/m', '.P', '.K', '.Ks', '.sub', '.nests', '.sub.g'}
        fprintf('help %-12s -> %s\n', [T name{1}], flat(help([T name{1}]), work));
    end
    fprintf('methods(''%s'') -> %s\n', T, strjoin(kept(methods(T)), ' '));
    c = meta.class.fromName(T);
    fprintf('metaclass: methods %s; properties %s\n', strjoin(kept({c.MethodList.Name}), ' '), strjoin({c.PropertyList.Name}, ' '));
    p = meta.package.fromName(T);
    fprintf('metadata of the namespace: functions %s; classes %s; namespaces %s\n', strjoin(kept({p.FunctionList.Name}), ' '), strjoin({p.ClassList.Name}, ' '), strjoin({p.PackageList.Name}, ' '));
    fprintf('\n');
    lines = {'import ZqT.*; r = f();', 'import ZqT.*; r = K();', 'import ZqT.*; r = sub.g();', 'import ZqT.*; r = m();', 'import ZqT.*; r = P;', 'import ZqT.*; r = fs();', 'import ZqT.f; r = f();', 'import ZqT.m; r = m();', 'import ZqT.fs; r = fs();', 'import ZqT.sub.*; r = g();', 'import ZqT.sub.g; r = g();', 'import ZqT.K; r = K();'};
    shown(work, strrep(lines, 'ZqT', T));
end

fprintf('\n## an enumeration class\n');
path(old);
spill(work, 'enum/ZqE.m', sprintf('classdef ZqE\n%% ZQE help of the class.\nenumeration\nOnly, Fe, Ke, Se\nend\nend\n'));
spill(work, 'enum/+ZqE/Fe.m', sprintf(one, 'Fe', 'FE', 'Fe'));
spill(work, 'enum/+ZqE/f.m', sprintf(one, 'f', 'F', 'f'));
spill(work, 'enum/+ZqE/+Se/x.m', sprintf(one, 'x', 'X', '+Se/x'));
spill(work, 'enum/+ZqE/Ke.m', sprintf('classdef Ke\nend\n'));
addpath(fullfile(work, 'enum')); rehash
shown(work, {'ZqE.Only', 'ZqE.Fe', 'ZqE.Ke', 'ZqE.Se', 'ZqE.Se.x()', 'ZqE.f()'});

fprintf('\n## a function and a namespace of one name\n');
path(old);
spill(work, 'fun/zqg.m', sprintf(one, 'zqg', 'ZQG', 'none: zqg.m'));
spill(work, 'fun/+zqg/h.m', sprintf(one, 'h', 'H', 'h'));
addpath(fullfile(work, 'fun')); rehash
shown(work, {'zqg()', 'zqg.h()', 'zqg.nothere()'});
for name = {'zqg', 'zqg.h'}
    fprintf('which -all %s -> %s\n', name{1}, flat(evalc(['which(''' name{1} ''', ''-all'')']), work));
    fprintf('help %s -> %s\n', name{1}, flat(help(name{1}), work));
end
end

function text = the_class(more)
%THE_CLASS Return the class file, with one static method for each call.
text = sprintf(['classdef ZqT\n%% ZQT help of the class.\n' ...
    'properties (Constant)\n' ...
    'P = ''constant P'' %% P help of the constant.\n' ...
    'fc = ''constant fc'' %% FC help of the constant.\n' ...
    'Kc = ''constant Kc''\nnestc = ''constant nestc''\nend\n' ...
    'methods\n' ...
    'function r = run(obj)\n%% RUN help of the method.\nr = ''method run'';\nend\n' ...
    'function r = fq(obj)\n%% FQ help of the method.\nr = ''method fq'';\nend\nend\n' ...
    'methods (Static)\n' ...
    'function r = m()\n%% M help of the static method.\nr = ''static m'';\nend\n' ...
    'function r = fs()\n%% FS help of the static method.\nr = ''static fs'';\nend\n' ...
    'function r = Ks()\nr = ''static Ks'';\nend\n' ...
    'function r = nests()\nr = ''static nests'';\nend\n%s' ...
    'end\nend\n'], more);
end

function text = caller(name, code)
%CALLER Return a function that makes one call and returns what it gives.
if contains(code, '#')
    code = strrep(code, '#', '');
elseif ~contains(code, 'r = ')
    code = ['r = ' code];
end
text = sprintf('function r = %s()\n%s;\nend\n', name, code);
end

function shown(work, codes)
%SHOWN Print what each call gives from a function outside.
persistent n
if isempty(n), n = 0; end
for code = codes
    n = n + 1;
    name = sprintf('zqmore%d', n);
    spill(work, ['more/' name '.m'], caller(name, code{1}));
    addpath(fullfile(work, 'more')); rehash
    fprintf('%-34s -> %s\n', code{1}, tried([name '()']));
end
end

function text = tried(code)
%TRIED Return what a call gives, or the identifier of its error.
try
    r = eval(code);
    if ischar(r), text = r; else, text = ['object of ' class(r)]; end
catch e
    text = e.identifier;
    if isempty(text), text = e.message; end
end
end

function names = kept(names)
%KEPT Return the names without the callers of this script.
names = reshape(names(~startsWith(names, {'zqin', 'zqstat'})), 1, []);
end

function text = flat(text, work)
%FLAT Return a text on one line, with paths relative to WORK.
text = strrep(text, [work filesep], '');
text = regexprep(text, '<a href[^>]*>(.*?)</a>', '$1');
text = regexprep(strtrim(text), '\s*\n\s*', ' / ');
text = regexprep(text, '/ zqin\d+ -[^/]*', '');
end

function spill(root, name, text)
%SPILL Write a file below ROOT.
file = fullfile(root, name);
if ~isfolder(fileparts(file)), mkdir(fileparts(file)); end
h = fopen(file, 'w');
fwrite(h, text);
fclose(h);
end
