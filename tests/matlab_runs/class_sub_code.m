function class_sub_code(R)
% Which code below a subfolder of a class folder MATLAB calls, called in code.
% Each folder of subs is on the path with p. Below it are a namespace folder,
% a class folder and a plain file, with names that end in the folder's number,
% so that no class of one folder stays loaded for the next. No two names of one
% folder differ only by case, which Windows and macOS fold.
if ~isfolder(R), mkdir(R); end
fprintf('version %s\n', version);
subs = {'p/@ZqC/sub','p/@ZqC/sub/deeper','p/@ZqC/private/sub','p/@ZqC/@ZqI/x', ...
    'p/+n/@ZqD/sub','p/@ZqC/+q/x','p/plain'};
calls = { ...
    'nsfun',    'r = zqn#.zqf();'; ...
    'nsscript', 'zqn#.zqs; r = x;'; ...
    'nsdeep',   'r = zqn#.zqr.zqg();'; ...
    'nsclass',  'r = class(zqn#.ZqL());'; ...
    'nsclassf', 'r = class(zqn#.ZqW());'; ...
    'class',    'r = class(ZqK#());'; ...
    'method',   'r = zqm(ZqK#());'; ...
    'plain',    'r = zqh#();'};
spill(R,'p/@ZqC/ZqC.m','classdef ZqC\nend\n');
spill(R,'p/@ZqC/@ZqI/ZqI.m','classdef ZqI\nend\n');
spill(R,'p/+n/@ZqD/ZqD.m','classdef ZqD\nend\n');
for k = 1:numel(subs)
    s = subs{k}; n = sprintf('%d', k);
    spill(R,[s '/+zqn' n '/zqf.m'],'function r = zqf()\nr = zqp();\nend\n');
    spill(R,[s '/+zqn' n '/private/zqp.m'],'function r = zqp()\nr = ''function, private too'';\nend\n');
    spill(R,[s '/+zqn' n '/zqs.m'],'x = ''script'';\n');
    spill(R,[s '/+zqn' n '/+zqr/zqg.m'],'function r = zqg()\nr = ''function'';\nend\n');
    spill(R,[s '/+zqn' n '/@ZqL/ZqL.m'],'classdef ZqL\nend\n');
    spill(R,[s '/+zqn' n '/ZqW.m'],'classdef ZqW\nend\n');
    spill(R,[s '/@ZqK' n '/ZqK' n '.m'],['classdef ZqK' n '\nend\n']);
    spill(R,[s '/@ZqK' n '/zqm.m'],'function r = zqm(~)\nr = ''method'';\nend\n');
    spill(R,[s '/zqh' n '.m'],['function r = zqh' n '()\nr = ''function'';\nend\n']);
    for j = 1:size(calls,1)
        spill(R,['cur/zqc_' calls{j,1} n '.m'], ['function r = zqc_' calls{j,1} n ...
            '()\n' strrep(calls{j,2},'#',n) '\nend\n']);
    end
end
old = path; c = onCleanup(@() path(old)); cd(fullfile(R,'cur'));
for k = 1:numel(subs)
    s = subs{k}; n = sprintf('%d', k);
    path(old); addpath(fullfile(R,'p'), fullfile(R,s)); rehash
    fprintf('--- %s\n', s);
    for j = 1:size(calls,1)
        clear functions %#ok<CLFUNC>
        try, r = feval(['zqc_' calls{j,1} n]); catch e, r = e.identifier; end
        fprintf('  %-9s %s\n', calls{j,1}, r);
    end
end
end
function spill(R,f,t)
f = fullfile(R,f); if ~isfolder(fileparts(f)), mkdir(fileparts(f)); end
h = fopen(f,'w'); fprintf(h,t); fclose(h);
end
