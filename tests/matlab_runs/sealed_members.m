function sealed_members(work)
%SEALED_MEMBERS Run classes that inherit sealed methods, delete, and members with help.
%   sealed_members(WORK) builds small classes in the new folder WORK and prints
%   which class a method comes from when one superclass seals it, which delete a
%   class has from two superclasses, what help and methods say of an inherited
%   member, and how a property and a method of one name are used.
%
%   matlab -batch "cd('<this folder>'); sealed_members('<new folder>')"
fprintf('version %s\n', version);
feature('hotlinks', 'off'); warning('off', 'backtrace');
if ~isfolder(work), mkdir(work); end
work = char(java.io.File(work).getCanonicalPath());
old = path;
back = onCleanup(@() path(old));
addpath(work);

heading('1. a sealed method of one superclass');
first = sealed(work, 'Run', 'run', 'handle');
fprintf('%s\n', first{:});
same(first, sealed(work, 'Eq', 'eq', 'handle'), 'the method eq');
same(first, sealed(work, 'Val', 'run', ''), 'value classes');

heading('2. delete in two superclasses');
gone = 'methods#nfunction delete(~)#n%% DELETE of %s.#ndisp(''  delete of %s'')#nend#nend#n';
made = {
    'A'        'handle'    sprintf(gone, 'A', 'A')
    'B'        'handle'    sprintf(gone, 'B', 'B')
    'SubA'     'A'         sprintf(gone, 'SubA', 'SubA')
    'AB'       'A & B'     ''
    'BA'       'B & A'     ''
    'ASubA'    'A & SubA'  ''
    'SealedA'  'handle'    strrep(sprintf(gone, 'SealedA', 'SealedA'), 'methods', 'methods (Sealed)')
    };
write(work, made);
for name = {'AB', 'BA', 'ASubA', 'SealedA'}
    fprintf('%-7s < %-8s -> %s\n', name{1}, made{strcmp(made(:, 1), name{1}), 2}, member(name{1}, 'delete'));
end
for name = {'AB', 'BA', 'ASubA'}
    fprintf('\nhelp %s.delete\n%s', name{1}, help([name{1} '.delete']));
    fprintf('delete(%s())\n', name{1});
    delete(feval(name{1}));
end

heading('3. what a reader gets for an inherited member');
spill(work, 'Base.m', ['classdef Base < handle#n% BASE help#nproperties#n% SIZE of Base.#nsize = 1#nend#n' ...
    'methods#nfunction r = run(o)#n% RUN of Base.#nr = 1;#nend#nend#nend#n']);
spill(work, 'Sub.m', ['classdef Sub < Base#n% SUB help#n%#n% See also run#nmethods#nfunction walk(o)#n' ...
    '% WALK of Sub.#n%#n% See also run#nend#nend#nend#n']);
rehash;
fprintf('which run  -> %s\n', regexprep(which('run'), '^.*toolbox', '<matlabroot>/toolbox'));
for name = {'Sub.run', 'Sub/run', 'Sub.size'}
    fprintf('\nhelp %s\n%s', name{1}, help(name{1}));
end
fprintf('\nmethods(''Sub'')\n%s\n', strtrim(evalc('methods(''Sub'')')));
feature('hotlinks', 'on');
for name = {'Sub', 'Sub.walk'}
    links = regexp(evalc(['help ' name{1}]), 'See also[^\n]*', 'match');
    fprintf('\nhelp %s, with links\n%s\n', name{1}, strjoin(strtrim(links), newline));
end
feature('hotlinks', 'off');

heading('4. a property and a method of one name');
prop = 'properties#n% LEVEL, the property.#nlevel = "property"#nend#n';
runs = 'methods#nfunction r = level(o)#n% LEVEL, the method.#nr = "method";#nend#nend#n';
write(work, {
    'Prop'   'handle'       prop
    'Meth'   'handle'       runs
    'PM'     'Prop & Meth'  ''
    'MP'     'Meth & Prop'  ''
    'Own'    'Meth'         prop
    });
for name = {'PM', 'MP', 'Own'}
    lastwarn('');
    o = feval(name{1});
    fprintf('%-3s -> %s\n    o.level: %s, level(o): %s, help: %s, warning: ''%s''\n', name{1}, ...
        member(name{1}, 'level'), o.level, level(o), firstline(help([name{1} '.level'])), lastwarn);
end
end

function lines = sealed(work, prefix, key, top)
%SEALED Return one line for each class that has superclasses with the method KEY.
runs = ['methods#nfunction r = ' key '(varargin)#nr = "%s";#nend#nend#n'];
with = @(name, attributes) strrep(sprintf(runs, name), 'methods', ['methods (' attributes ')']);
made = {
    'N'     ''     sprintf(runs, 'N')
    'M'     ''     sprintf(runs, 'M')
    'S'     ''     with('S', 'Sealed')
    'T'     ''     with('T', 'Sealed')
    'Ab'    ''     ['methods (Abstract)#nr = ' key '(varargin)#nend#n']
    'P'     ''     ['properties#n' key ' = 1#nend#n']
    'Q'     'N'    sprintf(runs, 'Q')
    'R'     'N'    with('R', 'Sealed')
    'Hid'   ''     with('Hid', 'Hidden')
    'Prot'  ''     with('Prot', 'Access = protected')
    'SProt' ''     with('SProt', 'Sealed, Access = protected')
    'SStat' ''     with('SStat', 'Sealed, Static')
    };
asked = {'N & S', 'S & N', 'Ab & S', 'S & Ab', 'N & M & S', 'S & N & M', 'P & S', 'P & N & S', ...
    'Q & R', 'R & Q', 'N & M', 'S & T', 'N & Hid', 'N & Prot', 'N & SProt', 'SProt & N', 'N & SStat', 'SStat & N'};
for k = 1:numel(asked)
    made(end + 1, :) = {['Sub_' strrep(asked{k}, ' & ', '_')], asked{k}, ''}; %#ok<AGROW>
end
made = [made; {'Below1', 'Sub_S_N', ''; 'Below2', 'Sub_N_S', ''}];
for k = 1:size(made, 1)
    if ~isempty(made{k, 2})
        after = [' < ' prefix strrep(made{k, 2}, '& ', ['& ' prefix])];
    elseif ~isempty(top)
        after = [' < ' top];
    else
        after = '';
    end
    spill(work, [prefix made{k, 1} '.m'], ['classdef ' prefix made{k, 1} after '#n' made{k, 3} 'end#n']);
end
rehash;
lines = cell(numel(asked) + 2, 1);
for k = 1:numel(lines)
    [name, above] = made{size(made, 1) - numel(lines) + k, 1:2};
    text = strrep(member([prefix name], key), prefix, '');
    lines{k} = sprintf('%-6s < %-9s -> %s', strtok(name, '_'), above, strrep(text, ['''' key ''''], '''run'''));
end
end

function same(first, other, name)
%SAME Say whether the lines are those of the first run, or print those that differ.
differ = find(~strcmp(first, other));
fprintf('%s: %d of %d lines are the same\n', name, numel(first) - numel(differ), numel(first));
for k = differ'
    fprintf('  %s\n', other{k});
end
end

function text = member(name, key)
%MEMBER Return the classes that the members named KEY come from, or the error.
try
    info = matlab.metadata.Class.fromName(name);
    if isempty(info), error('sealed:notFound', 'MATLAB finds no class of this name'); end
    found = {};
    for each = info.PropertyList(strcmp({info.PropertyList.Name}, key))'
        found{end + 1} = ['the property of ' each.DefiningClass.Name]; %#ok<AGROW>
    end
    for each = info.MethodList(strcmp({info.MethodList.Name}, key))'
        found{end + 1} = ['the method of ' each.DefiningClass.Name]; %#ok<AGROW>
    end
    text = strjoin(found, ' and ');
catch e
    text = regexprep(e.message, '<[^>]*>', '');
    text = ['ERROR ' strtrim(regexprep(text, '\s*\n\s*', ' / '))];
end
end

function line = firstline(text)
line = strtrim(strtok(text, newline));
end

function heading(text)
fprintf('\n## %s\n', text);
end

function write(work, made)
%WRITE Write a class for each row: its name, its superclasses, its members.
for k = 1:size(made, 1)
    spill(work, [made{k, 1} '.m'], sprintf('classdef %s < %s#n%send#n', made{k, :}));
end
rehash;
end

function spill(work, name, text)
%SPILL Write a file; #n is a line end.
id = fopen(fullfile(work, name), 'w');
fwrite(id, strrep(text, '#n', newline));
fclose(id);
end
