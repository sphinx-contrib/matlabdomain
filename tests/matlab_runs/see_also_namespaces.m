function see_also_namespaces(work)
%SEE_ALSO_NAMESPACES Print which names of a "See also" line help links.
%   see_also_namespaces(WORK) writes a small project in the new folder WORK,
%   with namespaces on and off the search path and a plain folder, and prints
%   the "See also" line of a function's help with hot links, each link as
%   [target text].
%
%   matlab -batch "cd('<this folder>'); see_also_namespaces('<new folder>')"
fprintf('version %s\n', version);
if ~isfolder(work), mkdir(work); end
work = char(java.io.File(work).getCanonicalPath());
old = path;
back = onCleanup(@() path(old));
cd(work);

one = 'function %s()\n%%%s Help of %s.\nend\n';
files = { ...
    'src/+plot/line2.m', ...        % a namespace named like a MATLAB function
    'src/+geom/+util/h.m', ...      % a namespace with only a namespace in it
    'src/+pkg/K.m', ...             % a namespace with a function
    'src/+outer/+inner/d.m', ...
    'extras/+offns/f.m', ...        % a namespace off the search path
    'extras/+offns/+sub/g.m', ...
    'zqtools/t.m'};                 % a plain folder on the search path
for k = 1:numel(files)
    [folder, name] = fileparts(files{k});
    if ~isfolder(folder), mkdir(folder); end
    fid = fopen(files{k}, 'w');
    fprintf(fid, one, name, upper(name), name);
    fclose(fid);
end
names = ['PLOT, plot, geom, Geom, geom.util, GEOM.UTIL, pkg, pkg.K, ', ...
    'outer, outer.inner, offns, offns.sub, offns.f, zqtools, zqtools/'];
fid = fopen('src/draw.m', 'w');
fprintf(fid, 'function draw()\n%%DRAW Draws.\n%%\n%%   See also %s\nend\n', names);
fclose(fid);

addpath(fullfile(work, 'src'), fullfile(work, 'zqtools'));
feature('hotlinks', 1);
text = evalc('help draw');
line = regexp(text, 'See also[^\n]*', 'match', 'once');
line = regexprep(line, '<a href="matlab:help ([^ "]*)[^"]*">([^<]*)</a>', '[$1 $2]');
fprintf('%s\n', strtrim(line));
for name = {'geom', 'outer', 'pkg', 'offns.sub', 'zqtools'}
    shown = strtrim(evalc(['help ', name{1}]));
    shown = regexprep(shown, '\s+', ' ');
    fprintf('help %-9s -> %s\n', name{1}, shown(1:min(end, 70)));
end
end
