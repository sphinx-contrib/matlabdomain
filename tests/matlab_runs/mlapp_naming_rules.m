function mlapp_naming_rules(app, work, out)
%MLAPP_NAMING_RULES Record which names and places let MATLAB call an app.
%   mlapp_naming_rules(APP, WORK, OUT) builds small apps from the container APP
%   (reference/GUI.mlapp) in the new folder WORK, asks MATLAB about each, and
%   writes Markdown tables to the file OUT. Each case is built twice, as
%   .mlapp and as .m with the same class code, so a difference is one of the
%   file type. Run it again on a new release and compare the files:
%
%   matlab -batch "cd <this folder>; mlapp_naming_rules('<...>/GUI.mlapp', '<new folder>', '<out.md>')"
%
%   Made for ticket 14 of the 1.0 open issues.

if isfolder(work), error('zq:work', '%s exists: give a new folder', work); end
mkdir(work); mkdir(work, 'lib');
spill(fullfile(work, 'lib', 'zqran.m'), sprintf('function zqran(tag)\nglobal ZQRAN\nZQRAN = tag;\nend\n'));
addpath(fullfile(work, 'lib'));
box = struct('template', fullfile(work, 'template'), 'app', app);
unzip(app, box.template);
box.code = codeOf(box.template);
warning('off', 'all');

fid = fopen(out, 'w', 'n', 'UTF-8');
done = onCleanup(@() fclose(fid));
fprintf(fid, 'MATLAB %s, `namelengthmax` %d, %s.\n\n', version, namelengthmax, computer);

long = @(n) ['Zq' repmat('a', 1, n - 2)];

% name of the case, path of the file without extension, class inside, how code
% calls it, and other files: {path, class inside or '' for a function}
none = cell(0, 2);
host = {'@ZqHost/ZqHost.m', 'ZqHost'};
cases = {
    'valid name',                         'ZqOk',               'ZqOk',     'ZqOk()',            none
    'copy, the class not renamed',        'ZqCopy',             'ZqOther',  'ZqCopy()',          none
    'class differs in case only',         'zqcase',             'ZqCase',   'zqcase()',          none
    '`-` in the name',                    'zq-app',             'zq-app',   'feval(''zq-app'')', none
    '`-`, a valid class inside',          'zq-apq',             'zq_apq',   'feval(''zq-apq'')', none
    'space, a valid class inside',        'zq app',             'zq_app',   'feval(''zq app'')', none
    'leading digit',                      '9zq',                '9zq',      'feval(''9zq'')',    none
    'leading digit, a valid class',       '8zq',                'zq8',      'feval(''8zq'')',    none
    'leading `_`',                        '_zq',                '_zq',      'feval(''_zq'')',    none
    '63 characters',                      long(63),             long(63),   [long(63) '()'],     none
    '64 characters',                      long(64),             long(64),   [long(64) '()'],     none
    '200 characters',                     long(200),            long(200),  [long(200) '()'],    none
    'keyword',                            'while',              'while',    'while()',           none
    'keyword, a valid class',             'if',                 'zqif',     'if()',              none
    '`end`',                              'end',                'end',      'end()',             none
    'in a namespace',                     '+zqn/ZqIn',          'ZqIn',     'zqn.ZqIn()',        none
    'keyword in a namespace',             '+zqk/while',         'while',    'zqk.while()',       none
    'keyword in a namespace, valid class','+zqv/while',         'zqwhile',  'zqv.while()',       none
    '`end` in a namespace',               '+zqe/end',           'end',      'zqe.end()',         none
    'first namespace a keyword',          '+for/ZqF1',          'ZqF1',     'for.ZqF1()',        none
    'later namespace a keyword',          '+zql/+for/ZqF2',     'ZqF2',     'zql.for.ZqF2()',    none
    'later namespace `end`',              '+zqm/+end/ZqF3',     'ZqF3',     'zqm.end.ZqF3()',    none
    'namespace with a leading digit',     '+1zq/ZqF4',          'ZqF4',     'feval(''1zq.ZqF4'')', none
    'namespace with `-`',                 '+zq-n/ZqF5',         'ZqF5',     'feval(''zq-n.ZqF5'')', none
    'namespace of 64 characters',         ['+' long(64) '/ZqF6'],'ZqF6',    [long(64) '.ZqF6()'], none
    'class folder of its name',           '@ZqSelf/ZqSelf',     'ZqSelf',   'ZqSelf()',          none
    'the same in a namespace',            '+zqs/@ZqSelf/ZqSelf','ZqSelf',   'zqs.ZqSelf()',      none
    'another class folder, bare call',    '@ZqHost/ZqH1',       'ZqH1',     'ZqH1()',            host
    'another class folder, with object',  '@ZqHost/ZqH2',       'ZqH2',     'ZqH2(ZqHost)',      host
    'class folder without a class',       '@ZqAlone/ZqH3',      'ZqH3',     'ZqH3()',            none
    'class folder named by a keyword',    '@while/while',       'while',    'while()',           none
    'subfolder of a class folder',        '@ZqHost/sub/ZqH4',   'ZqH4',     'ZqH4()',            host
    'namespace in a class folder',        '@ZqHost/+p/ZqH5',    'ZqH5',     'ZqHost.p.ZqH5()',   host
    'private, from the parent folder',    'private/ZqP1',       'ZqP1',     'ZqP1()',            none
    'private keyword, from the parent',   'private/while',      'while',    'while()',           none
    };

fprintf(fid, '## Names and places\n\n');
fprintf(fid, '| Case | File | `what` | `exist` | `which` | `help` | Call in code | `feval` |\n');
fprintf(fid, '| --- | --- | --- | --- | --- | --- | --- | --- |\n');
for i = 1:size(cases, 1)
    for ext = {'.mlapp', '.m'}
        root = fullfile(work, sprintf('c%02d%s', i, strrep(ext{1}, '.', '_')));
        mkdir(root);
        others = cases{i, 5};
        for k = 1:size(others, 1)
            put(box, fullfile(root, others{k, 1}), others{k, 2}, others{k, 1});
        end
        file = [cases{i, 2} ext{1}];
        put(box, fullfile(root, file), cases{i, 3}, file);
        if strcmp(cases{i, 2}, 'end')
            r = askEnd(root);
        else
            r = ask(root, file, nameOf(cases{i, 2}), cases{i, 4});
        end
        fprintf(fid, '| %s | `%s` | %s | %s | %s | %s | %s | %s |\n', cases{i, 1}, short(file), r{:});
    end
end

% Several files of one name: which one runs. The path is v1, then v2.
orders = {
    '`.mlapp` and `.m` in one folder',        {'v1/ZqO1.mlapp', 'v1/ZqO1.m'},             'ZqO1'
    '`.mlapp` and `@f/f.m` in one folder',    {'v1/ZqO2.mlapp', 'v1/@ZqO2/ZqO2.m'},       'ZqO2'
    '`.m` and `@f/f.mlapp` in one folder',    {'v1/ZqO3.m', 'v1/@ZqO3/ZqO3.mlapp'},       'ZqO3'
    '`@f/f.mlapp` and `@f/f.m`',              {'v1/@ZqO4/ZqO4.mlapp', 'v1/@ZqO4/ZqO4.m'}, 'ZqO4'
    '`.mlapp` and `.m` in one namespace',     {'v1/+zqo/ZqO5.mlapp', 'v1/+zqo/ZqO5.m'},   'zqo.ZqO5'
    '`.m` first on the path, `.mlapp` later', {'v1/ZqO6.m', 'v2/ZqO6.mlapp'},             'ZqO6'
    '`.mlapp` first on the path, `.m` later', {'v1/ZqO7.mlapp', 'v2/ZqO7.m'},             'ZqO7'
    'app in another class folder, then `.m`', {'v1/@ZqHost/ZqO8.mlapp', 'v2/ZqO8.m'},     'ZqO8'
    'app in a class subfolder, then `.m`',    {'v1/@ZqHost/sub/ZqO9.mlapp', 'v2/ZqO9.m'}, 'ZqO9'
    'copied app not renamed, then `.m`',      {'v1/ZqOA.mlapp|ZqOther', 'v2/ZqOA.m'},     'ZqOA'
    'copied class not renamed, then `.m`',    {'v1/ZqOB.m|ZqOther', 'v2/ZqOB.m'},         'ZqOB'
    };
fprintf(fid, '\n## Several files of one name\n\nThe path is `v1`, then `v2`.\n\n');
fprintf(fid, '| Case | Files | Call in code | `which -all` |\n| --- | --- | --- | --- |\n');
for i = 1:size(orders, 1)
    root = fullfile(work, sprintf('o%02d', i));
    mkdir(fullfile(root, 'v1')); mkdir(fullfile(root, 'v2'));
    files = orders{i, 2};
    for k = 1:numel(files)
        part = strsplit(files{k}, '|');
        [~, stem] = fileparts(part{1});
        put(box, fullfile(root, part{1}), part{end}, part{1}, stem, numel(part) > 1);
        files{k} = part{1};
    end
    addpath(fullfile(root, 'v2')); addpath(fullfile(root, 'v1')); rehash
    result = inCode(fullfile(root, 'v1'), [orders{i, 3} '()'], root);
    all = which(orders{i, 3}, '-all');
    all = strjoin(cellfun(@(p) tidy(p, root), cellstr(all), 'UniformOutput', false), ', ');
    fprintf(fid, '| %s | `%s` | %s | %s |\n', orders{i, 1}, strjoin(files, '`, `'), result, dash(all));
    rmpath(fullfile(root, 'v1')); rmpath(fullfile(root, 'v2'));
    forget();
end

% The reference app with all its code, not the small class of the cases.
fprintf(fid, '\n## The whole reference app\n\n| File | Class inside | Call in code |\n| --- | --- | --- |\n');
root = fullfile(work, 'whole'); mkdir(root);
copyfile(app, fullfile(root, 'GUI.mlapp'));
copyfile(app, fullfile(root, 'ZqGuiCopy.mlapp'));
pack(box, fullfile(root, 'ZqGuiRenamed.mlapp'), ...
    regexprep(box.code, {'classdef GUI\>', 'function app = GUI\>'}, {'classdef ZqGuiRenamed', 'function app = ZqGuiRenamed'}));
addpath(root); rehash
for n = {'GUI', 'GUI'; 'ZqGuiCopy', 'GUI'; 'ZqGuiRenamed', 'ZqGuiRenamed'}'
    fprintf(fid, '| `%s.mlapp` | `%s` | %s |\n', n{1}, n{2}, whole(n{1}));
end
rmpath(root);
end

function s = whole(name)
try
    a = feval(name); s = ['an object of class `' class(a) '`']; delete(a);
catch e
    s = idOf(e);
end
end

function put(box, file, inner, tag, stem, renamed)
% Write one app or class file. In the second table INNER is the file's own path
% unless the case gives a class name of its own (RENAMED).
if nargin > 4 && ~renamed, inner = stem; end
folder = fileparts(file);
if ~isfolder(folder), mkdir(folder); end
code = sprintf(['classdef %s < matlab.apps.AppBase\n    %% HELP %s\n    methods (Access = public)\n' ...
    '        function app = %s(varargin)\n            zqran(''%s'');\n' ...
    '            if nargout == 0, clear app, end\n        end\n    end\nend\n'], inner, tag, inner, tag);
if endsWith(file, '.m'), spill(file, code); else, pack(box, file, code); end
end

function pack(box, file, code)
part = fullfile(box.template, 'matlab', 'document.xml');
old = fileread(part);
back = onCleanup(@() spill(part, old));
first = strfind(old, '<![CDATA['); last = strfind(old, ']]>');
spill(part, [old(1:first + 8) code old(last:end)]);
packed = [tempname '.zip'];
zip(packed, {'[Content_Types].xml', '_rels', 'metadata', 'appdesigner', 'matlab'}, box.template);
movefile(packed, file);
end

function code = codeOf(template)
text = fileread(fullfile(template, 'matlab', 'document.xml'));
code = extractBetween(text, '<![CDATA[', ']]>');
code = code{1};
end

function r = ask(root, file, name, call)
addpath(root); rehash
folder = fileparts(fullfile(root, file));
w = what(folder); seen = {};
for field = {'m', 'mlapp', 'classes', 'packages'}
    if ~isempty(w) && isfield(w, field{1})
        hit = w(1).(field{1});
        [~, stem, ext] = fileparts(file);
        if any(strcmp(hit, [stem ext])) || (strcmp(field{1}, 'classes') && any(strcmp(hit, stem)))
            seen{end + 1} = ['`' field{1} '`']; %#ok<AGROW>
        end
    end
end
r{1} = dash(strjoin(seen, ', '));
r{2} = sprintf('%d', exist(name)); %#ok<EXIST>
r{3} = dash(tidy(which(name), root));
text = strtrim(regexp(help(name), '[^\n]*\S[^\n]*', 'match', 'once'));
if contains(text, 'HELP'), text = 'its own'; end
r{4} = dash(short(char(text)));
r{5} = inCode(root, call, root);
r{6} = ran(@() feval(name), root);
rmpath(root);
forget();
end

function r = askEnd(root)
% A file named end on the path breaks MATLAB's own functions, which index with
% end, so only built-in functions run while it is there.
global ZQRAN
ZQRAN = '';
old = matlabpath;
spill(fullfile(root, 'zqcallend.m'), sprintf('function zqcallend()\nx = end();\nend\n'));
broken = '-'; called = ''; fevaled = '';
matlabpath([root pathsep old]);
found = exist('end'); where = which('end'); %#ok<EXIST>
try, fullfile('a', 'b'); catch e, broken = e.message; end
try, zqcallend; catch e, called = e.identifier; end
tagCall = ZQRAN; ZQRAN = '';
try, x = feval('end'); catch e, fevaled = e.identifier; end %#ok<NASGU>
tagFeval = ZQRAN;
matlabpath(old);
forget();
r = {'not run', sprintf('%d', found), dash(tidy(where, root)), ['not run; `fullfile` gives: ' broken], ...
    strtrim([tagCall ' `' called '`']), strtrim([tagFeval ' `' fevaled '`'])};
end

function s = inCode(folder, call, root)
% The call stands in a function file of its own in FOLDER, which is on the path,
% so it is parsed as code.
persistent n
if isempty(n), n = 0; end
n = n + 1;
caller = sprintf('zqcaller%d', n);
spill(fullfile(folder, [caller '.m']), sprintf('function %s()\nx = %s; %%#ok<NASGU>\nend\n', caller, call));
rehash
s = ran(@() feval(caller), root);
end

function s = ran(f, root)
global ZQRAN
ZQRAN = '';
try
    evalc('f();');
    s = '';
catch e
    s = idOf(e);
end
if ~isempty(ZQRAN), s = strtrim(['ran `' short(tidy(ZQRAN, root, true)) '` ' s]); end
s = dash(s);
end

function s = idOf(e)
if isempty(e.identifier), s = short(regexprep(e.message, '\s+', ' ')); else, s = ['`' e.identifier '`']; end
s = strrep(s, '|', '\|');
end

function s = tidy(p, root, plain)
s = strrep(strrep(char(p), [root filesep], ''), filesep, '/');
if nargin < 3 && ~isempty(s), s = ['`' short(regexprep(s, '^built-in.*/(\w+)\)?$', 'built-in $1')) '`']; end
end

function s = short(s)
s = regexprep(s, 'a{20,}', 'a…a');
end

function s = dash(s)
if isempty(s), s = '-'; end
end

function n = nameOf(stem)
% The MATLAB name a file at this place would have.
parts = strsplit(stem, '/');
space = parts(startsWith(parts, '+'));
n = strjoin([cellfun(@(p) p(2:end), space, 'UniformOutput', false), parts(end)], '.');
end

function spill(file, text)
f = fopen(file, 'w', 'n', 'UTF-8'); fwrite(f, text, 'char'); fclose(f);
end

function forget()
evalin('base', 'clear classes'); rehash
end
