function search_path_export(work)
%SEARCH_PATH_EXPORT Run the export of the search path on a small project.
%   search_path_export(WORK) builds a project in the new folder WORK, puts its
%   folders on the path and runs the MATLAB code of matlab-checks-21.md, the
%   code that the documentation gives for matlab_src_search_path.
%
%   matlab -batch "cd('<this folder>'); search_path_export('<new folder>')"
record = fullfile(fileparts(mfilename('fullpath')), 'matlab-checks-21.md');
snippet = regexp(fileread(record), '(?<=```matlab\r?\n).*?(?=```)', 'match', 'once');
fprintf('version %s\n', version);
mkdir(work);
work = char(java.io.File(work).getCanonicalPath());
old = path;
start = pwd;
back = onCleanup(@() leave(old, start));
cd(work);

for file = {'real/root.m', 'real/zeta/z.m', 'real/tools/f.m', 'real/v1/+pkg/g.m', ...
        'real/priv/private/p.m', 'real/shapes/@C/C.m', 'real/.venv/lib/v.m', ...
        'real/tools/data/a.txt', 'real/empty/note.txt', 'real/apps/a.mlapp', ...
        'real/tools/private/x/ax.m', 'real-too/r.m', 'out/ext/e.m', 'empty/none.txt', ...
        'real/a b/s.m'}
    name = fullfile(work, file{1});
    if ~isfolder(fileparts(name)), mkdir(fileparts(name)); end
    id = fopen(name, 'w'); fprintf(id, '%% a comment\n'); fclose(id);
end
links = {'out', 'real/linked'; 'real', 'proj'; 'real/zeta', 'real/again'};
for k = 1:size(links, 1)
    if ispc
        system(sprintf('mklink /J "%s" "%s"', fullfile(work, links{k, 2}), fullfile(work, links{k, 1})));
    else
        system(sprintf('ln -s "%s" "%s"', fullfile(work, links{k, 1}), fullfile(work, links{k, 2})));
    end
end

addpath(genpath(fullfile(work, 'real')));
addpath(fullfile(work, 'real', '.venv', 'lib'), fullfile(work, 'out', 'ext'), ...
    fullfile(work, 'real-too'), fullfile(work, 'real', 'tools', 'private', 'x'));
addpath(fullfile(work, 'real', 'zeta'));
addpath(fullfile(work, 'proj', 'v1'), '-end');

fprintf('\n## the path below the example\n');
all = strsplit(path, pathsep);
all = all(startsWith(all, work));
all = strrep(strrep(all, [work filesep], ''), filesep, '/');
fprintf('%s\n', all{:});
rows = {'the root as a full path', fullfile(work, 'real'); ...
    'the root through a link', fullfile(work, 'proj'); ...
    'the root as a relative path', 'real'; ...
    'the root with a separator at its end', [fullfile(work, 'real') filesep]; ...
    'a root with nothing on the path', fullfile(work, 'empty')};
for k = 1:size(rows, 1)
    fprintf('\n## %s\n', rows{k, 1});
    run_snippet(strrep(snippet, '<the project root>', rows{k, 2}));
end
fprintf('\n## a root whose only folder on the path is itself\n');
path(old);
addpath(fullfile(work, 'real'));
run_snippet(strrep(snippet, '<the project root>', 'real'));
fprintf('\nthe current folder is as before: %d\n', strcmp(pwd, work));
end

function leave(old, start)
path(old);
cd(start);
end

function run_snippet(code)
% In a workspace of its own, as a script would run it.
eval(code);
end
