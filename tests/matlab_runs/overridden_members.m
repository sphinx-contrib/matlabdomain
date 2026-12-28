function overridden_members(work)
%OVERRIDDEN_MEMBERS Run classes whose superclasses declare one member, and function lines.
%   overridden_members(WORK) builds small classes in the new folder WORK and prints
%   which class a member comes from when several superclasses declare it, and which
%   outputs MATLAB accepts on a function line and in a call.
%
%   matlab -batch "cd('<this folder>'); overridden_members('<new folder>')"
fprintf('version %s\n', version);
if ~isfolder(work), mkdir(work); end
work = char(java.io.File(work).getCanonicalPath());
old = path;
back = onCleanup(@() path(old));
addpath(work);

own = 'properties#nlevel = 1#nend#n';
runs = 'methods#nfunction r = level(o)#nr = 1;#nend#nend#n';
made = {
    % 1. The method of Base, overridden on one way up.
    'Base'       'handle'         runs
    'Plain'      'Base'           ''
    'Longer'     'Plain'          ''
    'Changed'    'Base'           runs
    'Again'      'Base'           runs
    'First'      'Changed & Plain'  ''
    'Second'     'Plain & Changed'  ''
    'Deep'       'Longer & Changed' ''
    'Twice'      'Changed & Again'  ''
    % 2. A property and a method that meet, the method overridden.
    'Prop'       'handle'         own
    'Event'      'handle'         'events#nlevel#nend#n'
    'Other'      'handle'         runs
    'Early'      'Prop & Base'    ''
    'Late'       'Early & Changed'  ''
    'Redone'     'Early'          runs
    % 3. Superclasses that have nothing to do with each other.
    'TwoProps'   'Prop & PropToo' ''
    'PropToo'    'handle'         own
    'TwoMethods' 'Base & Other'   ''
    'OwnProp'    'Base & Other'   own
    'EventProp'  'Event & Prop'   ''
    'Hidden'     'handle'         strrep(runs, 'methods', 'methods (Access = private)')
    'PastHidden' 'Hidden & Base'  ''
    'Asks'       'handle'         'methods (Abstract)#nr = level(o)#nend#n'
    'AsksProp'   'handle'         'properties (Abstract)#nlevel#nend#n'
    'AskedFirst' 'Asks & Base'    ''
    'AskedLast'  'Base & Asks'    ''
    'AskedProp'  'AsksProp & Prop' ''
    'AsksAgain'  'Base'           'methods (Abstract)#nr = level(o)#nend#n'
    'AsksOther'  'Other'          'methods (Abstract)#nr = level(o)#nend#n'
    'AskedTwice' 'AsksAgain & AsksOther' ''
    'AskedThird' 'Base & Other & AsksAgain' ''
    };
for k = 1:size(made, 1)
    spill(work, [made{k, 1} '.m'], sprintf('classdef %s < %s#n%send#n', made{k, :}));
end
rehash;

heading('1. a method that one superclass overrides');
cellfun(@level, {'First', 'Second', 'Deep', 'Twice'});
heading('2. a property and a method that meet');
cellfun(@level, {'Early', 'Late', 'Redone'});
heading('3. superclasses that have no common one');
cellfun(@level, {'TwoProps', 'TwoMethods', 'OwnProp', 'EventProp', 'PastHidden', ...
    'AskedFirst', 'AskedLast', 'AskedProp', 'AskedTwice', 'AskedThird'});

heading('4. the outputs of a function line');
lines = {'r', '[r]', '[a, b]', '[a b]', '[]', '~', '[~]', '[~, b]', '...', '[a, ...]'};
for k = 1:numel(lines)
    name = sprintf('line%d', k);
    spill(work, [name '.m'], sprintf('function %s = %s(x)#nr = 1; a = 1; b = 1;#nend#n', lines{k}, name));
    rehash;
    try
        fprintf('function %-9s = f(x) -> %d outputs\n', lines{k}, nargout(name));
    catch
        fprintf('function %-9s = f(x) -> ERROR\n', lines{k});
    end
end

heading('5. the outputs of a call');
calls = {'~', '[~]', '[~, n]'};
for k = 1:numel(calls)
    try
        evalc([calls{k} ' = size(1)']);
        fprintf('%-6s = size(1) -> runs\n', calls{k});
    catch
        fprintf('%-6s = size(1) -> ERROR\n', calls{k});
    end
end
end

function level(name)
%LEVEL Print the classes that the members named level come from, or the error.
try
    info = matlab.metadata.Class.fromName(name);
    if isempty(info), error('overridden:notFound', 'MATLAB finds no class of this name'); end
    found = {};
    for each = info.PropertyList(strcmp({info.PropertyList.Name}, 'level'))'
        found{end + 1} = ['the property of ' each.DefiningClass.Name]; %#ok<AGROW>
    end
    for each = info.MethodList(strcmp({info.MethodList.Name}, 'level'))'
        if ischar(each.Access) && strcmp(each.Access, 'private'), continue, end
        found{end + 1} = ['the method of ' each.DefiningClass.Name]; %#ok<AGROW>
    end
    fprintf('%-10s -> %s\n', name, strjoin(found, ' and '));
catch e
    text = regexprep(e.message, '<[^>]*>', '');
    fprintf('%-10s -> ERROR %s\n', name, strtrim(regexprep(text, '\s*\n\s*', ' / ')));
end
end

function heading(text)
fprintf('\n## %s\n', text);
end

function spill(work, name, text)
%SPILL Write a file; #n is a line end.
id = fopen(fullfile(work, name), 'w');
fwrite(id, strrep(text, '#n', newline));
fclose(id);
end
