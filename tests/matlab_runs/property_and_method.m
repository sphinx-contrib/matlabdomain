function property_and_method(work)
%PROPERTY_AND_METHOD Run a property and a method file of one name.
%   property_and_method(WORK) builds small examples in the new folder WORK and
%   prints what MATLAB does with a property and a method file of one name, alone,
%   beside a function of the namespace, and over superclasses, and what help shows
%   for the forms of a function line.
%
%   matlab -batch "cd('<this folder>'); property_and_method('<new folder>')"
fprintf('version %s\n', version);
if ~isfolder(work), mkdir(work); end
work = char(java.io.File(work).getCanonicalPath());
old = path;
back = onCleanup(@() path(old));
cd(work);

% Every class has methods that read the name from inside. A file is written by
% spill(work, name, text); #n is a line end.
via = 'methods#nfunction r = viaDot(o)#nr = o.area;#nend#nfunction r = viaCall(o)#nr = area(o);#nend#nend#n';
prop = 'properties#n%% AREA comment of the property.#narea = ''property''#nend#n';
constant = 'properties (Constant)#n%% AREA comment of the constant.#narea = ''constant''#nend#n';
method = 'function r = area(varargin)#n%% AREA help of the method file.#nr = ''method file'';#nend#n';
space = 'function r = area(varargin)#n%% AREA help of the namespace function.#nr = ''namespace function'';#nend#n';

heading('1. a property and a method file');
spill(work, 'one/@Zq1/Zq1.m', ['classdef Zq1#n' prop via 'end#n']);
spill(work, 'one/@Zq1/area.m', method);
asked(work, 'one', 'Zq1');

heading('2. the same and a function of the namespace');
spill(work, 'two/@Zq2/Zq2.m', ['classdef Zq2#n' prop via 'end#n']);
spill(work, 'two/@Zq2/area.m', method);
spill(work, 'two/+Zq2/area.m', space);
asked(work, 'two', 'Zq2');

heading('3. a constant and a method file');
spill(work, 'three/@Zq3/Zq3.m', ['classdef Zq3#n' constant via 'end#n']);
spill(work, 'three/@Zq3/area.m', method);
asked(work, 'three', 'Zq3');

heading('4. a constant, a method file and a function of the namespace');
spill(work, 'four/@Zq4/Zq4.m', ['classdef Zq4#n' constant via 'end#n']);
spill(work, 'four/@Zq4/area.m', method);
spill(work, 'four/+Zq4/area.m', space);
asked(work, 'four', 'Zq4');

heading('5. a property, a method file and its signature in a methods block');
spill(work, 'five/@Zq5/Zq5.m', ['classdef Zq5#n' prop 'methods#nr = area(o)#nend#nend#n']);
spill(work, 'five/@Zq5/area.m', method);
asked(work, 'five', 'Zq5');

heading('6. the same, declared static');
spill(work, 'six/@Zq6/Zq6.m', ['classdef Zq6#n' prop 'methods (Static)#nr = area(varargin)#nend#nend#n']);
spill(work, 'six/@Zq6/area.m', method);
asked(work, 'six', 'Zq6');

heading('7. a private property and a method file');
spill(work, 'seven/@Zq7/Zq7.m', ['classdef Zq7#n' strrep(prop, 'properties', 'properties (Access = private)') via 'end#n']);
spill(work, 'seven/@Zq7/area.m', method);
asked(work, 'seven', 'Zq7');

heading('8. a class that inherits both');
spill(work, 'eight/@Zq8/Zq8.m', ['classdef Zq8#n' prop via 'end#n']);
spill(work, 'eight/@Zq8/area.m', method);
spill(work, 'eight/Zq8s.m', 'classdef Zq8s < Zq8#nend#n');
asked(work, 'eight', 'Zq8s');

heading('9. the superclass has the method file, the class the property');
spill(work, 'nine/@Zq9/Zq9.m', 'classdef Zq9#nend#n');
spill(work, 'nine/@Zq9/area.m', method);
spill(work, 'nine/Zq9s.m', ['classdef Zq9s < Zq9#n' prop 'end#n']);
asked(work, 'nine', 'Zq9s');

heading('10. the superclass has the property, the class the method file');
spill(work, 'ten/Zq10.m', ['classdef Zq10#n' prop 'end#n']);
spill(work, 'ten/@Zq10s/Zq10s.m', 'classdef Zq10s < Zq10#nend#n');
spill(work, 'ten/@Zq10s/area.m', method);
asked(work, 'ten', 'Zq10s');

heading('11. one superclass has the property, another the method file');
spill(work, 'eleven/Zq11p.m', ['classdef Zq11p#n' prop 'end#n']);
spill(work, 'eleven/@Zq11m/Zq11m.m', 'classdef Zq11m#nend#n');
spill(work, 'eleven/@Zq11m/area.m', method);
spill(work, 'eleven/Zq11s.m', 'classdef Zq11s < Zq11p & Zq11m#nend#n');
asked(work, 'eleven', 'Zq11s');

heading('12. a superclass that has both, and the class a method file too');
spill(work, 'twelve/@Zq12/Zq12.m', ['classdef Zq12#n' prop 'end#n']);
spill(work, 'twelve/@Zq12/area.m', method);
spill(work, 'twelve/@Zq12s/Zq12s.m', 'classdef Zq12s < Zq12#nend#n');
spill(work, 'twelve/@Zq12s/area.m', strrep(method, 'the method file', 'its own method file'));
asked(work, 'twelve', 'Zq12s');

heading('14. a protected property and a method file');
spill(work, 'thirteen/@Zq13/Zq13.m', ['classdef Zq13#n' strrep(prop, 'properties', 'properties (Access = protected)') via 'end#n']);
spill(work, 'thirteen/@Zq13/area.m', method);
asked(work, 'thirteen', 'Zq13');

heading('15. the superclass has the method in its class file, the class the property');
block = ['methods#n' method 'end#n'];
spill(work, 'fifteen/Zq15.m', ['classdef Zq15#n' block 'end#n']);
spill(work, 'fifteen/Zq15s.m', ['classdef Zq15s < Zq15#n' prop 'end#n']);
asked(work, 'fifteen', 'Zq15s');

heading('16. the superclass has the property, the class the method in its class file');
spill(work, 'sixteen/Zq16.m', ['classdef Zq16#n' prop 'end#n']);
spill(work, 'sixteen/Zq16s.m', ['classdef Zq16s < Zq16#n' block 'end#n']);
asked(work, 'sixteen', 'Zq16s');

heading('17. one superclass has the property, another the method in its class file');
spill(work, 'seventeen/Zq17p.m', ['classdef Zq17p#n' prop 'end#n']);
spill(work, 'seventeen/Zq17m.m', ['classdef Zq17m#n' block 'end#n']);
spill(work, 'seventeen/Zq17s.m', 'classdef Zq17s < Zq17p & Zq17m#nend#n');
asked(work, 'seventeen', 'Zq17s');

heading('18. a superclass with a private property and a method file');
spill(work, 'eighteen/@Zq18/Zq18.m', ['classdef Zq18#n' strrep(prop, 'properties', 'properties (Access = private)') 'end#n']);
spill(work, 'eighteen/@Zq18/area.m', method);
spill(work, 'eighteen/Zq18s.m', 'classdef Zq18s < Zq18#nend#n');
asked(work, 'eighteen', 'Zq18s');

heading('19. the superclass has the method file, the class a private property');
spill(work, 'nineteen/@Zq19/Zq19.m', 'classdef Zq19#nend#n');
spill(work, 'nineteen/@Zq19/area.m', method);
spill(work, 'nineteen/Zq19s.m', ['classdef Zq19s < Zq19#n' strrep(prop, 'properties', 'properties (Access = private)') 'end#n']);
asked(work, 'nineteen', 'Zq19s');

heading('20. a class with a method file and a superclass with both: the superclass''s by name');
over = 'function r = area(o)#nr = area@Zq20(o);#nend#n';
spill(work, 'twenty/@Zq20/Zq20.m', ['classdef Zq20#n' prop 'end#n']);
spill(work, 'twenty/@Zq20/area.m', method);
spill(work, 'twenty/@Zq20s/Zq20s.m', 'classdef Zq20s < Zq20#nend#n');
spill(work, 'twenty/@Zq20s/area.m', over);
asked(work, 'twenty', 'Zq20s');

heading('21. the superclass has the property, the class a private method');
spill(work, 'twentyone/Zq21.m', ['classdef Zq21#n' prop 'end#n']);
spill(work, 'twentyone/Zq21s.m', ['classdef Zq21s < Zq21#nmethods (Access = private)#n' method 'end#n' via 'end#n']);
asked(work, 'twentyone', 'Zq21s');

heading('13. the function lines that help shows');
lines = { ...
    'zqs0', 'function zqs0(x)', ''; ...
    'zqs1', 'function r = zqs1(x)', 'r = 1;'; ...
    'zqs2', 'function [r] = zqs2(x)', 'r = 1;'; ...
    'zqs3', 'function [total, count] = zqs3(x, y)', 'total = 1; count = 1;'; ...
    'zqs4', 'function [total count] = zqs4(x)', 'total = 1; count = 1;'; ...
    'zqs5', 'function [total,count]=zqs5(x,y)', 'total = 1; count = 1;'; ...
    'zqs6', ['function [total, ... first' newline '    count] = zqs6(x)'], 'total = 1; count = 1;'; ...
    'zqs7', 'function [] = zqs7(x)', ''; ...
    'zqs8', 'function varargout = zqs8(varargin)', 'varargout = {1};'; ...
    'zqs9', 'function [r, varargout] = zqs9', 'r = 1; varargout = {};'; ...
    'zqs10', 'function r = zqs10', 'r = 1;'; ...
    'zqs11', 'function [~, r] = zqs11(x)', 'r = 1;'; ...
    'zqs12', 'function r = zqs12(~, y)', 'r = 1;'};
for k = 1:size(lines, 1)
    spill(work, ['lines/' lines{k, 1} '.m'], [strrep(lines{k, 2}, '%', '%%') '#n' lines{k, 3} '#nend#n']);
end
members = ['methods#nfunction obj = Zqc(r)#nend#nfunction [a, b] = two(obj, k)#na = 1; b = 1;#nend#nend#n' ...
    'methods (Static)#nfunction [r] = st(x)#nr = 1;#nend#nend#nmethods (Abstract)#n[a, b] = ab(obj)#nend#n'];
spill(work, 'lines/Zqc.m', ['classdef Zqc#n' members 'end#n']);
path(old); addpath(fullfile(work, 'lines')); rehash
for name = [lines(:, 1)' {'Zqc.Zqc', 'Zqc.two', 'Zqc.st', 'Zqc.ab'}]
    fprintf('%-8s %s\n', name{1}, flat(tried(sprintf('help(''%s'')', name{1}))));
end
end

function asked(work, folder, T)
%ASKED Print what each way of asking for the name area gives.
addpath(fullfile(work, folder)); rehash
calls = {'%s().area', 'area(%s())', '%s.area', '%s.area()', '%s.area(%s())', '%s().area()', ...
    '%s().viaDot()', '%s().viaCall()', 'isprop(%s(), ''area'')', 'ismethod(%s(), ''area'')', ...
    'help(''%s.area'')', 'help(''%s/area'')', 'which(''%s.area'')', 'which(''%s/area'')', ...
    'feval(''%s.area'')'};
for c = calls
    code = strrep(c{1}, '%s', T);
    fprintf('%-28s | %s\n', code, strrep(flat(tried(code)), [work filesep], ''));
end
found = checkcode(which(T));
for k = 1:numel(found)
    if contains(found(k).message, 'area'), fprintf('checkcode line %d: %s\n', found(k).line, found(k).message); end
end
end

function text = tried(code)
%TRIED Return what a call gives, or the identifier and message of its error.
try
    value = eval(code);
    if ischar(value) || isstring(value), text = char(value); else, text = mat2str(value); end
catch e
    text = sprintf('ERROR %s: %s', e.identifier, regexprep(e.message, '<[^>]*>', ''));
end
end

function text = flat(text)
%FLAT Put a text on one line, without links.
text = strtrim(regexprep(regexprep(text, '<[^>]*>', ''), '\s*\n\s*', ' / '));
if isempty(text), text = '(nothing)'; end
end

function heading(text)
fprintf('\n## %s\n', text);
end

function spill(work, name, text)
%SPILL Write a file; #n is a line end, %% a percent sign.
file = fullfile(work, name);
folder = fileparts(file);
if ~isfolder(folder), mkdir(folder); end
id = fopen(file, 'w');
fwrite(id, strrep(strrep(text, '#n', newline), '%%', '%'));
fclose(id);
end
