function class_sub_edges(R)
% Which plain folders below a class folder still give names, called in code.
if ~isfolder(R), mkdir(R); end
fprintf('version %s\n', version('-release'));
subs = {'p/@ZqC/sub','p/@ZqC/private/sub','p/@ZqC/+q/x','p/@ZqC/+q/x/y','p/@ZqC/+q/+r/x','p/@ZqC/+q/private/x','p/@ZqC/x/+q/y','p/@ZqC/@ZqI/x','p/@ZqC/+q/@ZqI/x','p/+n/@ZqD/+q/x','p/plain'};
spill(R,'p/@ZqC/ZqC.m','classdef ZqC\nend\n');
spill(R,'p/+n/@ZqD/ZqD.m','classdef ZqD\nend\n');
spill(R,'cur/zqrun.m','function r = zqrun()\nr = zqf();\nend\n');
spill(R,'cur/zqruns.m','function r = zqruns()\nzqs\nr = x;\nend\n');
spill(R,'cur/zqrunc.m','function r = zqrunc()\nr = class(ZqK());\nend\n');
for k = 1:numel(subs)
    s = subs{k};
    spill(R,[s '/zqf.m'],'function r = zqf()\nr = zqpriv();\nend\n');
    spill(R,[s '/zqs.m'],'x = ''script'';\n');
    spill(R,[s '/ZqK.m'],'classdef ZqK\nend\n');
    spill(R,[s '/private/zqpriv.m'],'function r = zqpriv()\nr = ''function, private too'';\nend\n');
end
old = path; c = onCleanup(@() path(old)); cd(fullfile(R,'cur'));
for k = 1:numel(subs)
    s = subs{k};
    path(old); addpath(fullfile(R,'p'), fullfile(R,s)); rehash
    fprintf('--- %s\n', s);
    for f = {'zqrun','zqruns','zqrunc'}
        clear functions %#ok<CLFUNC>
        try, r = feval(f{1}); catch e, r = e.identifier; end
        fprintf('  %-7s %s\n', f{1}, r);
    end
end
end
function spill(R,f,t)
f = fullfile(R,f); if ~isfolder(fileparts(f)), mkdir(fileparts(f)); end
h = fopen(f,'w'); fprintf(h,t); fclose(h);
end
