function same_name_members(work)
%SAME_NAME_MEMBERS Run classes that have two members of one name.
%   same_name_members(WORK) builds small classes in the new folder WORK and prints
%   which pairs of members of one name MATLAB accepts, in one classdef, beside a
%   method file and by inheritance; what an enumeration member is; and which
%   classes are the superclasses of a class.
%
%   matlab -batch "cd('<this folder>'); same_name_members('<new folder>')"
fprintf('version %s\n', version);
if ~isfolder(work), mkdir(work); end
work = char(java.io.File(work).getCanonicalPath());
old = path;
back = onCleanup(@() path(old));
addpath(work);

kinds = {'property', 'constant', 'event', 'enumeration', 'method', 'static'};
blocks = {
    'properties#nlevel#nend#n'
    'properties (Constant)#nlevel = 5#nend#n'
    'events#nlevel#nend#n'
    'enumeration#nlevel#nend#n'
    'methods#nfunction r = level(o)#nr = 1;#nend#nend#n'
    'methods (Static)#nfunction r = level()#nr = 1;#nend#nend#n'
    };
count = numel(kinds);

heading('1. two members named level in one classdef');
for a = 1:count
    for b = a:count
        name = sprintf('One_%s_%s', kinds{a}, kinds{b});
        spill(work, [name '.m'], ['classdef ' name parent([a b]) '#n' blocks{a} blocks{b} 'end#n']);
        members(name);
    end
end

heading('2. a member and a method file, @C/level.m');
for a = 1:4
    name = ['File_' kinds{a}];
    spill(work, ['@' name '/' name '.m'], ['classdef ' name parent(a) '#n' blocks{a} 'end#n']);
    spill(work, ['@' name '/level.m'], 'function r = level(o)#nr = 1;#nend#n');
    members(name);
end

heading('3. an inherited member and one of the class''s own');
for a = [1 2 3 5 6]
    base = ['Base_' kinds{a}];
    spill(work, [base '.m'], ['classdef ' base ' < handle#n' blocks{a} 'end#n']);
    for b = 1:count
        name = sprintf('Sub_%s_%s', kinds{a}, kinds{b});
        spill(work, [name '.m'], ['classdef ' name ' < ' base '#n' blocks{b} 'end#n']);
        members(name);
    end
end

heading('4. an enumeration member');
spill(work, 'Shade.m', 'classdef Shade#nenumeration#nred#nblue#nend#nproperties (Constant)#nBest = 1#nend#nend#n');
spill(work, 'Darker.m', 'classdef Darker < Shade#nend#n');
rehash;
info = matlab.metadata.Class.fromName('Shade');
fprintf('class(Shade.red)       -> %s\n', class(Shade.red));
fprintf('isprop(Shade.red, ..)  -> %d\n', isprop(Shade.red, 'red'));
fprintf('PropertyList           -> %s\n', strjoin({info.PropertyList.Name}, ', '));
fprintf('EnumerationMemberList  -> %s\n', strjoin({info.EnumerationMemberList.Name}, ', '));
members('Darker');

heading('5. the superclasses of a class');
spill(work, 'Top.m', 'classdef Top < handle#nend#n');
spill(work, 'Middle.m', 'classdef Middle < Top#nend#n');
spill(work, 'Bottom.m', 'classdef Bottom < Middle#nend#n');
rehash;
info = matlab.metadata.Class.fromName('Bottom');
fprintf('superclasses(''Bottom'') -> %s\n', strjoin(superclasses('Bottom')', ', '));
fprintf('SuperclassList         -> %s\n', strjoin({info.SuperclassList.Name}, ', '));
end

function members(name)
%MEMBERS Print the members named level of a class, or why MATLAB refuses it.
rehash;
try
    info = matlab.metadata.Class.fromName(name);
    if isempty(info), error('same:notFound', 'MATLAB finds no class of this name'); end
    lists = {info.PropertyList, info.MethodList, info.EventList, info.EnumerationMemberList};
    words = {'property', 'method', 'event', 'enumeration member'};
    found = {};
    for k = 1:numel(lists)
        if ~isempty(lists{k}) && any(strcmp({lists{k}.Name}, 'level')), found{end + 1} = words{k}; end %#ok<AGROW>
    end
    fprintf('%-28s -> %s\n', name, strjoin(found, ' and '));
catch e
    text = regexprep(e.message, '<[^>]*>', '');
    fprintf('%-28s -> ERROR %s\n', name, strtrim(regexprep(text, '\s*\n\s*', ' / ')));
end
end

function text = parent(chosen)
%PARENT Return the superclass: events need a handle class.
if any(chosen == 3), text = ' < handle'; else, text = ''; end
end

function heading(text)
fprintf('\n## %s\n', text);
end

function spill(work, name, text)
%SPILL Write a file; #n is a line end.
file = fullfile(work, name);
folder = fileparts(file);
if ~isfolder(folder), mkdir(folder); end
id = fopen(file, 'w');
fwrite(id, strrep(text, '#n', newline));
fclose(id);
end
